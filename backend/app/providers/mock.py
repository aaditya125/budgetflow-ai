"""Deterministic mock provider adapter for credential-free demo mode and tests."""

from __future__ import annotations

import hashlib
import time

from app.core.exceptions import ProviderError
from app.providers.base import (
    ConnectionTestResult,
    GenerationRequest,
    GenerationResult,
    ProviderAdapter,
)


def _deterministic_token_count(text: str) -> int:
    words = len(text.split())
    return max(4, int(words * 1.35) + (len(text) % 5))


def _build_mock_reply(prompt: str, model_name: str, max_output_tokens: int) -> str:
    lower = prompt.lower()
    digest = hashlib.sha256(f"{model_name}:{prompt}".encode()).hexdigest()[:6]

    if "normaliz" in lower:
        body = (
            "Database normalization organizes relational tables to reduce redundancy and prevent "
            "update anomalies. Start with 1NF (atomic columns, no repeating groups), advance to "
            "2NF (every non-key column depends on the full primary key), and apply 3NF (remove "
            "transitive dependencies between non-key attributes). In cost-sensitive analytics "
            "systems like BudgetFlow AI, keep accounting tables normalized and aggregate read "
            "metrics in indexed queries."
        )
    elif "binary search" in lower:
        body = (
            "Binary search locates a target value inside a sorted array in O(log n) time by "
            "repeatedly halving the search interval. Maintain low and high pointers, compare the "
            "middle element against the target, and discard half the remaining elements each step "
            "until the value is found or low exceeds high."
        )
    elif "budget" in lower or "cost" in lower or "token" in lower:
        body = (
            "BudgetFlow AI controls AI API spending in three steps: (1) conservatively estimate "
            "and reserve the maximum possible USD cost in an atomic database transaction before "
            "calling a hosted model, (2) route eligible prompts to local Ollama models or lower-"
            "cost tiers according to policy, and (3) reconcile the reservation with reported "
            "token usage once the provider responds."
        )
    elif "hello" in lower or "hi" in lower:
        body = (
            "Hello! I am running on the deterministic BudgetFlow AI mock provider so you can "
            "explore routing policies, token tracking, and budget enforcement with zero API keys."
        )
    else:
        snippet = prompt.strip().replace("\n", " ")
        if len(snippet) > 90:
            snippet = snippet[:87] + "..."
        body = (
            f"Simulated response for '{snippet}'. This deterministic reply demonstrates "
            "BudgetFlow AI gateway routing, pre-flight reservation math, and post-call usage "
            "reconciliation without calling an external paid API. Configure Ollama for local "
            "inference or set OPENAI_API_KEY in your environment for live hosted requests."
        )

    prefix = f"[Simulated · {model_name} · #{digest}] "
    full = prefix + body
    # Approximate max_output_tokens ceiling cleanly (roughly 4 chars/token)
    max_chars = max(60, max_output_tokens * 4)
    if len(full) > max_chars:
        full = full[: max_chars - 3].rstrip() + "..."
    return full


class MockProviderAdapter(ProviderAdapter):
    """Deterministic local mock adapter that never makes external network calls."""

    provider_type = "mock"

    def __init__(
        self,
        *,
        fail_mode: str | None = None,
    ) -> None:
        # fail_mode used strictly in automated tests: "confirmed", "uncertain", or None
        self.fail_mode = fail_mode

    def is_configured(self) -> bool:
        return True

    async def test_connection(
        self, *, base_url: str | None = None, timeout_seconds: float = 10.0
    ) -> ConnectionTestResult:
        return ConnectionTestResult(
            connected=True,
            status="connected",
            message="Deterministic mock provider is ready (no API key required).",
            latency_ms=4,
            available_models=[
                "mock-local-fast",
                "mock-cloud-budget",
                "mock-cloud-premium",
            ],
        )

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        started = time.perf_counter()
        if self.fail_mode == "confirmed":
            raise ProviderError(
                "Simulated confirmed provider failure (no charge incurred).",
                uncertain=False,
                error_code="mock_confirmed_failure",
                status_code=502,
            )
        if self.fail_mode == "uncertain":
            raise ProviderError(
                "Simulated timeout after upstream dispatch (reservation held conservatively).",
                uncertain=True,
                error_code="mock_timeout_uncertain",
                status_code=504,
            )

        text = _build_mock_reply(request.prompt, request.model_name, request.max_output_tokens)
        input_tokens = _deterministic_token_count(
            f"{request.system_prompt or ''} {request.prompt}".strip()
        )
        output_tokens = min(request.max_output_tokens, _deterministic_token_count(text))

        # Deterministic synthetic latency reflecting tier characteristics.
        digest_int = int(hashlib.sha256(request.prompt.encode()).hexdigest()[:4], 16)
        if "local" in request.model_name:
            latency_ms = 180 + (digest_int % 220)
        elif "premium" in request.model_name:
            latency_ms = 520 + (digest_int % 480)
        else:
            latency_ms = 260 + (digest_int % 300)

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return GenerationResult(
            text=text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=max(elapsed_ms, latency_ms),
            usage_reported=True,
            finish_reason="stop",
            raw_model=request.model_name,
        )
