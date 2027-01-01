"""Unit and contract tests for the BudgetFlow AI Python SDK."""

from __future__ import annotations

from decimal import Decimal

import httpx
import pytest
from budgetflow import (
    BudgetExceededError,
    BudgetFlow,
    RoutingError,
)


def _mock_transport(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url="http://localhost:8000")


def test_sdk_generate_parses_typed_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/generate"
        return httpx.Response(
            200,
            json={
                "request_id": "req_123",
                "text": "Database normalization removes redundancy.",
                "provider": "mock",
                "model": "mock-local-fast",
                "model_tier": "local",
                "is_local": True,
                "routing_policy": "local_first",
                "routing_reason": "Local-first policy selected mock-local-fast.",
                "usage": {"input_tokens": 12, "output_tokens": 24, "total_tokens": 36},
                "estimated_cost_usd": "0.000000",
                "hosted_cost_usd": "0.000000",
                "estimated_cost_inr": "0.00",
                "hosted_cost_inr": "0.00",
                "cost_status": "local_no_api_cost",
                "latency_ms": 210,
                "status": "completed",
                "demo": True,
                "fallback_used": False,
                "currency_note": "INR estimated",
            },
        )

    client = BudgetFlow(client=_mock_transport(handler))
    res = client.generate(
        prompt="Explain normalization.", routing="local_first", max_output_tokens=200
    )
    assert res.request_id == "req_123"
    assert res.is_local is True
    assert res.usage.total_tokens == 36
    assert res.hosted_cost_usd == Decimal("0.000000")


def test_sdk_maps_budget_exceeded_error() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            json={"error_code": "budget_exceeded", "message": "Monthly budget exceeded."},
        )

    client = BudgetFlow(client=_mock_transport(handler))
    with pytest.raises(BudgetExceededError) as exc:
        client.generate(prompt="Hello", routing="cloud_only")
    assert exc.value.status_code == 429


def test_sdk_maps_local_only_routing_error() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={
                "error_code": "local_only_violation",
                "message": "Local-only policy refused cloud model.",
            },
        )

    client = BudgetFlow(client=_mock_transport(handler))
    with pytest.raises(RoutingError):
        client.generate(prompt="Secret", routing="local_only", model="mock-cloud-premium")
