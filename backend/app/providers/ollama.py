"""Ollama local model provider adapter using httpx."""

from __future__ import annotations

import time

import httpx

from app.core.config import get_settings
from app.core.exceptions import ProviderError
from app.providers.base import (
    ConnectionTestResult,
    GenerationRequest,
    GenerationResult,
    ProviderAdapter,
)


class OllamaProviderAdapter(ProviderAdapter):
    """Talks to a local Ollama daemon over HTTP (default http://localhost:11434)."""

    provider_type = "ollama"

    def __init__(self, base_url: str | None = None, timeout_seconds: float | None = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.timeout_seconds = timeout_seconds or settings.ollama_timeout_seconds

    def is_configured(self) -> bool:
        return bool(self.base_url)

    async def test_connection(
        self, *, base_url: str | None = None, timeout_seconds: float = 10.0
    ) -> ConnectionTestResult:
        target = (base_url or self.base_url).rstrip("/")
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.get(f"{target}/api/tags")
            latency_ms = int((time.perf_counter() - started) * 1000)
            if response.status_code != 200:
                return ConnectionTestResult(
                    connected=False,
                    status="disconnected",
                    message=f"Ollama responded with HTTP {response.status_code}.",
                    latency_ms=latency_ms,
                )
            data = response.json()
            models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
            msg = (
                f"Connected to Ollama ({len(models)} model(s) discovered)."
                if models
                else "Connected to Ollama, but no models are pulled yet."
            )
            return ConnectionTestResult(
                connected=True,
                status="connected",
                message=msg,
                latency_ms=latency_ms,
                available_models=models,
            )
        except httpx.RequestError as exc:
            latency_ms = int((time.perf_counter() - started) * 1000)
            return ConnectionTestResult(
                connected=False,
                status="disconnected",
                message=f"Could not reach Ollama at {target}: {type(exc).__name__}.",
                latency_ms=latency_ms,
            )

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        target = (request.base_url or self.base_url).rstrip("/")
        timeout = request.timeout_seconds or self.timeout_seconds
        payload: dict[str, object] = {
            "model": request.model_name,
            "prompt": request.prompt,
            "stream": False,
            "options": {
                "num_predict": request.max_output_tokens,
                "temperature": request.temperature,
            },
        }
        if request.system_prompt:
            payload["system"] = request.system_prompt

        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(f"{target}/api/generate", json=payload)
        except httpx.ConnectError as exc:
            raise ProviderError(
                f"Unable to connect to Ollama at {target}. Ensure Ollama is running.",
                uncertain=False,
                error_code="ollama_unreachable",
                status_code=503,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "Ollama request timed out before returning a response.",
                uncertain=True,
                error_code="ollama_timeout",
                status_code=504,
            ) from exc
        except httpx.RequestError as exc:
            raise ProviderError(
                f"Ollama network error: {type(exc).__name__}.",
                uncertain=False,
                error_code="ollama_network_error",
                status_code=502,
            ) from exc

        latency_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code == 404:
            raise ProviderError(
                f"Ollama model '{request.model_name}' not found. Run 'ollama pull "
                f"{request.model_name}' first.",
                uncertain=False,
                error_code="ollama_model_not_found",
                status_code=404,
            )
        if response.status_code >= 500:
            raise ProviderError(
                f"Ollama server error (HTTP {response.status_code}).",
                uncertain=True,
                error_code="ollama_server_error",
                status_code=502,
            )
        if response.status_code >= 400:
            raise ProviderError(
                f"Ollama rejected request (HTTP {response.status_code}).",
                uncertain=False,
                error_code="ollama_bad_request",
                status_code=response.status_code,
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise ProviderError(
                "Ollama returned malformed JSON.",
                uncertain=True,
                error_code="ollama_invalid_response",
                status_code=502,
            ) from exc

        text = str(data.get("response", ""))
        prompt_tokens = data.get("prompt_eval_count")
        eval_tokens = data.get("eval_count")
        usage_reported = prompt_tokens is not None and eval_tokens is not None
        return GenerationResult(
            text=text,
            input_tokens=int(prompt_tokens or max(1, len(request.prompt) // 4)),
            output_tokens=int(eval_tokens or max(1, len(text) // 4)),
            latency_ms=latency_ms,
            usage_reported=usage_reported,
            finish_reason=str(data.get("done_reason") or "stop"),
            raw_model=str(data.get("model") or request.model_name),
        )
