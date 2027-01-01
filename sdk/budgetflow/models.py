"""Typed dataclass response models for the BudgetFlow AI SDK."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True, slots=True)
class TokenUsage:
    input_tokens: int
    output_tokens: int
    total_tokens: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TokenUsage:
        inp = int(data.get("input_tokens", 0))
        out = int(data.get("output_tokens", 0))
        return cls(
            input_tokens=inp,
            output_tokens=out,
            total_tokens=int(data.get("total_tokens", inp + out)),
        )


@dataclass(frozen=True, slots=True)
class GenerateResponse:
    request_id: str
    text: str
    provider: str
    model: str
    model_tier: str
    is_local: bool
    routing_policy: str
    routing_reason: str
    usage: TokenUsage
    estimated_cost_usd: Decimal
    hosted_cost_usd: Decimal
    estimated_cost_inr: Decimal
    hosted_cost_inr: Decimal
    cost_status: str
    latency_ms: int
    status: str
    demo: bool
    fallback_used: bool
    currency_note: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GenerateResponse:
        return cls(
            request_id=str(data["request_id"]),
            text=str(data["text"]),
            provider=str(data["provider"]),
            model=str(data["model"]),
            model_tier=str(data.get("model_tier", "unknown")),
            is_local=bool(data.get("is_local", False)),
            routing_policy=str(data.get("routing_policy", "")),
            routing_reason=str(data.get("routing_reason", "")),
            usage=TokenUsage.from_dict(data.get("usage", {})),
            estimated_cost_usd=Decimal(str(data.get("estimated_cost_usd", "0"))),
            hosted_cost_usd=Decimal(str(data.get("hosted_cost_usd", "0"))),
            estimated_cost_inr=Decimal(str(data.get("estimated_cost_inr", "0"))),
            hosted_cost_inr=Decimal(str(data.get("hosted_cost_inr", "0"))),
            cost_status=str(data.get("cost_status", "unknown")),
            latency_ms=int(data.get("latency_ms", 0)),
            status=str(data.get("status", "completed")),
            demo=bool(data.get("demo", False)),
            fallback_used=bool(data.get("fallback_used", False)),
            currency_note=str(data.get("currency_note", "")),
        )


@dataclass(frozen=True, slots=True)
class UsageSummary:
    is_demo: bool
    display_currency: str
    monthly_spend_usd: Decimal
    monthly_budget_usd: Decimal
    remaining_budget_usd: Decimal
    budget_utilization_pct: float
    total_requests: int
    local_requests: int
    hosted_requests: int
    local_request_pct: float

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UsageSummary:
        return cls(
            is_demo=bool(data["is_demo"]),
            display_currency=str(data["display_currency"]),
            monthly_spend_usd=Decimal(str(data["monthly_spend_usd"])),
            monthly_budget_usd=Decimal(str(data["monthly_budget_usd"])),
            remaining_budget_usd=Decimal(str(data["remaining_budget_usd"])),
            budget_utilization_pct=float(data["budget_utilization_pct"]),
            total_requests=int(data["total_requests"]),
            local_requests=int(data["local_requests"]),
            hosted_requests=int(data["hosted_requests"]),
            local_request_pct=float(data["local_request_pct"]),
        )


@dataclass(frozen=True, slots=True)
class BudgetInfo:
    id: str
    name: str
    period: str
    limit_usd: Decimal
    committed_usd: Decimal
    remaining_usd: Decimal
    utilization_pct: float
    status: str
    is_demo: bool

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BudgetInfo:
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            period=str(data["period"]),
            limit_usd=Decimal(str(data["limit_usd"])),
            committed_usd=Decimal(str(data["committed_usd"])),
            remaining_usd=Decimal(str(data["remaining_usd"])),
            utilization_pct=float(data["utilization_pct"]),
            status=str(data["status"]),
            is_demo=bool(data["is_demo"]),
        )
