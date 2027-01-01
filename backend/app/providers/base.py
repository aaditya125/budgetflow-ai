"""Abstract provider adapter interface for BudgetFlow AI."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(slots=True)
class GenerationRequest:
    prompt: str
    model_name: str
    max_output_tokens: int
    system_prompt: str | None = None
    temperature: float = 0.7
    timeout_seconds: float = 60.0
    base_url: str | None = None


@dataclass(slots=True)
class GenerationResult:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    usage_reported: bool = True
    finish_reason: str | None = None
    raw_model: str | None = None


@dataclass(slots=True)
class ConnectionTestResult:
    connected: bool
    status: str  # connected, disconnected, unconfigured
    message: str
    latency_ms: int = 0
    available_models: list[str] = field(default_factory=list)


class ProviderAdapter(ABC):
    """Common interface implemented by Ollama, OpenAI, and Mock providers."""

    provider_type: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if required runtime credentials/configuration exist."""

    @abstractmethod
    async def test_connection(
        self, *, base_url: str | None = None, timeout_seconds: float = 10.0
    ) -> ConnectionTestResult:
        """Check provider reachability without exposing credentials."""

    @abstractmethod
    async def generate(self, request: GenerationRequest) -> GenerationResult:
        """Execute a completion request against the provider."""
