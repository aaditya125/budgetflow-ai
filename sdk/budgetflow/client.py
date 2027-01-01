"""Synchronous HTTP client for the BudgetFlow AI gateway REST API."""

from __future__ import annotations

from typing import Any

import httpx

from budgetflow.exceptions import (
    AuthenticationError,
    BudgetExceededError,
    BudgetFlowError,
    ProviderError,
    RoutingError,
    StrictBudgetError,
    ValidationError,
)
from budgetflow.models import BudgetInfo, GenerateResponse, UsageSummary


def _raise_for_error(response: httpx.Response) -> None:
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    code = str(payload.get("error_code", f"http_{response.status_code}"))
    message = str(payload.get("message") or response.text or f"HTTP {response.status_code}")
    details = payload.get("details") if isinstance(payload.get("details"), dict) else {}

    kwargs = {"status_code": response.status_code, "error_code": code, "details": details}
    if response.status_code == 401:
        raise AuthenticationError(message, **kwargs)
    if code == "budget_exceeded" or response.status_code == 429:
        raise BudgetExceededError(message, **kwargs)
    if code == "strict_budget_unbounded":
        raise StrictBudgetError(message, **kwargs)
    if code in {
        "local_only_violation",
        "cloud_only_violation",
        "no_local_model_available",
        "no_cloud_model_available",
        "no_providers_configured",
        "model_unavailable",
        "invalid_routing_policy",
    }:
        raise RoutingError(message, **kwargs)
    if response.status_code in (400, 422):
        raise ValidationError(message, **kwargs)
    if response.status_code in (502, 503, 504):
        raise ProviderError(message, **kwargs)
    raise BudgetFlowError(message, **kwargs)


class BudgetFlow:
    """Client wrapper for the BudgetFlow AI gateway API."""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        *,
        api_key: str | None = None,
        timeout: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=self.base_url, timeout=timeout)

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        try:
            response = self._client.request(
                method,
                path,
                json=json,
                params=params,
                headers=self._headers(),
                timeout=self.timeout,
            )
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"Gateway request timed out after {self.timeout}s.",
                error_code="gateway_timeout",
            ) from exc
        except httpx.RequestError as exc:
            raise BudgetFlowError(
                f"Could not connect to BudgetFlow AI gateway at {self.base_url}: {exc}",
                error_code="connection_error",
            ) from exc

        if response.status_code >= 400:
            _raise_for_error(response)
        if response.status_code == 204:
            return None
        return response.json()

    def health(self) -> dict[str, Any]:
        return dict(self._request("GET", "/health"))

    def generate(
        self,
        prompt: str,
        *,
        routing: str = "local_first",
        model: str | None = None,
        system_prompt: str | None = None,
        max_output_tokens: int = 300,
        temperature: float = 0.7,
        demo: bool | None = None,
    ) -> GenerateResponse:
        payload: dict[str, Any] = {
            "prompt": prompt,
            "routing": routing,
            "max_output_tokens": max_output_tokens,
            "temperature": temperature,
        }
        if model is not None:
            payload["model"] = model
        if system_prompt is not None:
            payload["system_prompt"] = system_prompt
        if demo is not None:
            payload["demo"] = demo
        data = self._request("POST", "/api/v1/generate", json=payload)
        return GenerateResponse.from_dict(data)

    def usage_summary(self, *, mode: str | None = None) -> UsageSummary:
        params = {"mode": mode} if mode else None
        data = self._request("GET", "/api/v1/usage/summary", params=params)
        return UsageSummary.from_dict(data)

    def list_budgets(self, *, mode: str | None = None) -> list[BudgetInfo]:
        params = {"mode": mode} if mode else None
        data = self._request("GET", "/api/v1/budgets", params=params)
        return [BudgetInfo.from_dict(item) for item in data]

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> BudgetFlow:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()
