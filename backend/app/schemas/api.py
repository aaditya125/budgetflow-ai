"""Typed Pydantic v2 schemas for BudgetFlow AI REST API v1."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

RoutingPolicy = Literal[
    "local_first",
    "local_only",
    "cloud_only",
    "budget_aware_fallback",
    "lowest_cost",
]
BudgetPeriod = Literal["daily", "monthly"]
ExceededAction = Literal["reject", "fallback_local"]
CurrencyCode = Literal["USD", "INR"]


class ErrorEnvelope(BaseModel):
    error_code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str
    version: str
    environment: str
    demo_mode_default: bool
    database: str = "ok"


class TokenUsageSchema(BaseModel):
    input_tokens: int
    output_tokens: int
    total_tokens: int


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=32000)
    system_prompt: str | None = Field(default=None, max_length=8000)
    routing: RoutingPolicy | None = None
    model: str | None = Field(default=None, max_length=120)
    max_output_tokens: int = Field(default=300, ge=1, le=16384)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    demo: bool | None = None


class GenerateResponse(BaseModel):
    request_id: str
    text: str
    provider: str
    model: str
    model_tier: str
    is_local: bool
    routing_policy: str
    routing_reason: str
    usage: TokenUsageSchema
    estimated_cost_usd: str
    hosted_cost_usd: str
    estimated_cost_inr: str
    hosted_cost_inr: str
    cost_status: str
    latency_ms: int
    status: str
    demo: bool
    currency_note: str
    fallback_used: bool = False
    created_at: datetime


class BudgetCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    period: BudgetPeriod
    limit_usd: Decimal = Field(..., gt=Decimal("0"))
    warning_threshold_pct: int = Field(default=80, ge=1, le=100)
    timezone: str = Field(default="Asia/Kolkata", min_length=1, max_length=64)
    exceeded_action: ExceededAction = "fallback_local"
    strict_mode: bool = True
    enabled: bool = True
    is_demo: bool = False


class BudgetUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    limit_usd: Decimal | None = Field(default=None, gt=Decimal("0"))
    warning_threshold_pct: int | None = Field(default=None, ge=1, le=100)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    exceeded_action: ExceededAction | None = None
    strict_mode: bool | None = None
    enabled: bool | None = None


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    period: str
    period_key: str
    limit_usd: str
    limit_inr_estimate: str
    settled_usd: str
    reserved_usd: str
    uncertain_held_usd: str
    committed_usd: str
    remaining_usd: str
    remaining_inr_estimate: str
    utilization_pct: float
    warning_threshold_pct: int
    status: str  # healthy, warning, exceeded
    timezone: str
    exceeded_action: str
    strict_mode: bool
    enabled: bool
    is_demo: bool
    updated_at: datetime


class ProviderUpdateRequest(BaseModel):
    base_url: str | None = Field(default=None, max_length=255)
    enabled: bool | None = None
    timeout_seconds: float | None = Field(default=None, ge=1.0, le=300.0)


class ProviderResponse(BaseModel):
    id: str
    name: str
    provider_type: str
    base_url: str | None
    is_local: bool
    enabled: bool
    configured: bool
    credentials_source: str  # "none", "env:OPENAI_API_KEY", "local_daemon"
    timeout_seconds: float
    connection_status: str
    last_checked_at: datetime | None
    last_error: str | None
    model_count: int


class ProviderTestResponse(BaseModel):
    provider_id: str
    connected: bool
    status: str
    message: str
    latency_ms: int
    available_models: list[str] = Field(default_factory=list)


class ModelCreateRequest(BaseModel):
    provider_id: str = Field(..., min_length=1, max_length=64)
    model_name: str = Field(..., min_length=1, max_length=120)
    display_name: str = Field(..., min_length=1, max_length=160)
    tier: Literal["local", "budget_cloud", "premium_cloud"] = "budget_cloud"
    is_local: bool = False
    enabled: bool = True
    pricing_known: bool = True
    input_cost_per_1m_usd: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    output_cost_per_1m_usd: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    context_window: int = Field(default=16384, ge=512, le=2000000)
    max_output_tokens: int = Field(default=4096, ge=64, le=128000)


class ModelUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=160)
    tier: Literal["local", "budget_cloud", "premium_cloud"] | None = None
    enabled: bool | None = None
    pricing_known: bool | None = None
    input_cost_per_1m_usd: Decimal | None = Field(default=None, ge=Decimal("0"))
    output_cost_per_1m_usd: Decimal | None = Field(default=None, ge=Decimal("0"))
    max_output_tokens: int | None = Field(default=None, ge=64, le=128000)


class ModelResponse(BaseModel):
    id: str
    provider_id: str
    provider_name: str
    provider_type: str
    model_name: str
    display_name: str
    tier: str
    is_local: bool
    enabled: bool
    pricing_known: bool
    input_cost_per_1m_usd: str
    output_cost_per_1m_usd: str
    context_window: int
    max_output_tokens: int
    is_demo_model: bool


class RoutingSettingsResponse(BaseModel):
    default_policy: RoutingPolicy
    local_only_global: bool
    fallback_to_local: bool
    strict_budget_mode: bool
    preferred_local_model: str | None
    preferred_cloud_model: str | None
    updated_at: datetime


class RoutingSettingsUpdateRequest(BaseModel):
    default_policy: RoutingPolicy | None = None
    local_only_global: bool | None = None
    fallback_to_local: bool | None = None
    strict_budget_mode: bool | None = None
    preferred_local_model: str | None = Field(default=None, max_length=120)
    preferred_cloud_model: str | None = Field(default=None, max_length=120)


class AppSettingsResponse(BaseModel):
    display_currency: CurrencyCode
    usd_to_inr_rate: str
    exchange_rate_updated_at: datetime
    exchange_rate_source: str
    exchange_rate_is_estimate: bool = True
    demo_mode: bool
    store_prompt_content: bool
    retention_days: int
    timezone: str
    theme: str
    updated_at: datetime


class AppSettingsUpdateRequest(BaseModel):
    display_currency: CurrencyCode | None = None
    usd_to_inr_rate: Decimal | None = Field(default=None, gt=Decimal("0"), le=Decimal("1000"))
    demo_mode: bool | None = None
    store_prompt_content: bool | None = None
    retention_days: int | None = Field(default=None, ge=1, le=3650)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    theme: Literal["dark", "light"] | None = None

    @field_validator("usd_to_inr_rate")
    @classmethod
    def check_rate(cls, v: Decimal | None) -> Decimal | None:
        if v is not None and v <= 0:
            raise ValueError("usd_to_inr_rate must be positive")
        return v


class RequestLogItem(BaseModel):
    id: str
    is_demo: bool
    provider_name: str
    model_name: str
    model_tier: str
    is_local: bool
    routing_policy: str
    routing_reason: str
    input_tokens: int
    output_tokens: int
    max_output_tokens: int
    estimated_cost_usd: str
    actual_cost_usd: str
    actual_cost_inr_estimate: str
    cost_status: str
    latency_ms: int
    status: str
    error_code: str | None
    error_message: str | None
    prompt_stored: bool
    created_at: datetime


class RequestLogDetail(RequestLogItem):
    prompt_text: str | None = None
    response_text: str | None = None
    reservations: list[dict[str, Any]] = Field(default_factory=list)


class PaginatedRequestsResponse(BaseModel):
    items: list[RequestLogItem]
    total: int
    page: int
    page_size: int
    total_pages: int
    is_demo: bool


class DailySpendPoint(BaseModel):
    date: str
    label: str
    hosted_cost_usd: str
    hosted_cost_inr_estimate: str
    requests: int
    local_requests: int
    hosted_requests: int
    input_tokens: int
    output_tokens: int


class DistributionSlice(BaseModel):
    key: str
    label: str
    requests: int
    percentage: float
    cost_usd: str
    cost_inr_estimate: str


class BudgetWarningItem(BaseModel):
    budget_id: str
    name: str
    period: str
    status: str
    utilization_pct: float
    message: str


class UsageSummaryResponse(BaseModel):
    is_demo: bool
    period: str
    timezone: str
    display_currency: CurrencyCode
    usd_to_inr_rate: str
    exchange_rate_updated_at: datetime
    exchange_rate_is_estimate: bool = True
    monthly_spend_usd: str
    monthly_spend_inr_estimate: str
    monthly_budget_usd: str
    monthly_budget_inr_estimate: str
    remaining_budget_usd: str
    remaining_budget_inr_estimate: str
    budget_utilization_pct: float
    daily_spend_usd: str
    daily_spend_inr_estimate: str
    total_requests: int
    local_requests: int
    hosted_requests: int
    rejected_requests: int
    failed_requests: int
    local_request_pct: float
    total_input_tokens: int
    total_output_tokens: int
    avg_latency_ms: int
    warnings: list[BudgetWarningItem]
    recent_requests: list[RequestLogItem]
    providers_online: int
    providers_total: int


class DemoActionResponse(BaseModel):
    status: str
    message: str
    demo_requests: int
    demo_budgets: int
