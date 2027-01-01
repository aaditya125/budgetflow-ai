"""OpenAI-compatible hosted provider adapter reading credentials strictly from env."""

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


class OpenAIProviderAdapter(ProviderAdapter):
    """Hosted OpenAI Chat Completions adapter.

    API keys are read strictly from the OPENAI_API_KEY environment variable and
    are never persisted in SQLite, logged, or returned to frontend clients.
    """

    provider_type = "openai"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        settings = get_settings()
        self._api_key = api_key if api_key is not None else settings.openai_api_key
        self.base_url = (base_url or settings.openai_base_url).rstrip("/")
        self.timeout_seconds = timeout_seconds or settings.openai_timeout_seconds

    def is_configured(self) -> bool:
        return bool(self._api_key and self._api_key.strip())

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    async def test_connection(
        self, *, base_url: str | None = None, timeout_seconds: float = 10.0
    ) -> ConnectionTestResult:
        if not self.is_configured():
            return ConnectionTestResult(
                connected=False,
                status="unconfigured",
                message="OPENAI_API_KEY is not set in the server environment.",
                latency_ms=0,
            )

        target = (base_url or self.base_url).rstrip("/")
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.get(f"{target}/models", headers=self._headers())
            latency_ms = int((time.perf_counter() - started) * 1000)
            if response.status_code == 401:
                return ConnectionTestResult(
                    connected=False,
                    status="disconnected",
                    message="OpenAI rejected the configured API key (HTTP 401).",
                    latency_ms=latency_ms,
                )
            if response.status_code != 200:
                return ConnectionTestResult(
                    connected=False,
                    status="disconnected",
                    message=f"OpenAI connection check returned HTTP {response.status_code}.",
                    latency_ms=latency_ms,
                )
            data = response.json()
            models = [m.get("id", "") for m in data.get("data", []) if m.get("id")][:25]
            return ConnectionTestResult(
                connected=True,
                status="connected",
                message="Connected to OpenAI API successfully.",
                latency_ms=latency_ms,
                available_models=models,
            )
        except httpx.RequestError as exc:
            latency_ms = int((time.perf_counter() - started) * 1000)
            return ConnectionTestResult(
                connected=False,
                status="disconnected",
                message=f"Failed to reach OpenAI endpoint: {type(exc).__name__}.",
                latency_ms=latency_ms,
            )

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        if not self.is_configured():
            raise ProviderError(
                "OPENAI_API_KEY is not configured in the environment.",
                uncertain=False,
                error_code="openai_unconfigured",
                status_code=503,
            )

        target = (request.base_url or self.base_url).rstrip("/")
        timeout = request.timeout_seconds or self.timeout_seconds
        messages: list[dict[str, str]] = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})

        payload = {
            "model": request.model_name,
            "messages": messages,
            "max_tokens": request.max_output_tokens,
            "temperature": request.temperature,
        }

        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{target}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
        except httpx.ConnectError as exc:
            # Never reached upstream -> confirmed failure, safe to release reservation.
            raise ProviderError(
                "Could not establish connection to OpenAI API.",
                uncertain=False,
                error_code="openai_connect_error",
                status_code=503,
            ) from exc
        except httpx.ReadTimeout as exc:
            # Request may have been billed upstream -> hold reservation conservatively.
            raise ProviderError(
                "OpenAI API timed out after request dispatch; budget reservation held.",
                uncertain=True,
                error_code="openai_timeout_uncertain",
                status_code=504,
            ) from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "OpenAI API request timed out; budget reservation held conservatively.",
                uncertain=True,
                error_code="openai_timeout_uncertain",
                status_code=504,
            ) from exc
        except httpx.RequestError as exc:
            raise ProviderError(
                f"OpenAI network interruption ({type(exc).__name__}); reservation held.",
                uncertain=True,
                error_code="openai_network_uncertain",
                status_code=502,
            ) from exc

        latency_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code in (400, 401, 403, 404, 422, 429):
            raise ProviderError(
                f"OpenAI API rejected the request (HTTP {response.status_code}).",
                uncertain=False,
                error_code=f"openai_http_{response.status_code}",
                status_code=response.status_code if response.status_code != 401 else 502,
            )
        if response.status_code >= 500:
            raise ProviderError(
                f"OpenAI server error (HTTP {response.status_code}); reservation held.",
                uncertain=True,
                error_code="openai_server_error",
                status_code=502,
            )

        try:
            data = response.json()
            choice = data["choices"][0]
            text = str(choice["message"]["content"] or "")
            finish_reason = choice.get("finish_reason")
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                "OpenAI returned an unexpected response payload; reservation held.",
                uncertain=True,
                error_code="openai_invalid_payload",
                status_code=502,
            ) from exc

        usage = data.get("usage")
        if isinstance(usage, dict) and "prompt_tokens" in usage and "completion_tokens" in usage:
            return GenerationResult(
                text=text,
                input_tokens=int(usage["prompt_tokens"]),
                output_tokens=int(usage["completion_tokens"]),
                latency_ms=latency_ms,
                usage_reported=True,
                finish_reason=finish_reason,
                raw_model=str(data.get("model") or request.model_name),
            )

        return GenerationResult(
            text=text,
            input_tokens=0,
            output_tokens=0,
            latency_ms=latency_ms,
            usage_reported=False,
            finish_reason=finish_reason,
            raw_model=str(data.get("model") or request.model_name),
        )
