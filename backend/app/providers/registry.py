"""Factory mapping provider_type strings to concrete adapter instances."""

from __future__ import annotations

from app.providers.base import ProviderAdapter
from app.providers.mock import MockProviderAdapter
from app.providers.ollama import OllamaProviderAdapter
from app.providers.openai import OpenAIProviderAdapter


def get_provider_adapter(
    provider_type: str,
    *,
    base_url: str | None = None,
    timeout_seconds: float | None = None,
) -> ProviderAdapter:
    if provider_type == "mock":
        return MockProviderAdapter()
    if provider_type == "ollama":
        return OllamaProviderAdapter(base_url=base_url, timeout_seconds=timeout_seconds)
    if provider_type == "openai":
        return OpenAIProviderAdapter(base_url=base_url, timeout_seconds=timeout_seconds)
    raise ValueError(f"Unsupported provider type: {provider_type!r}")
