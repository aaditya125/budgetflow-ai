"""Versioned REST API v1 endpoints for BudgetFlow AI."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from math import ceil

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import verify_optional_api_key
from app.budgets.reservations import compute_budget_utilization
from app.core.exceptions import NotFoundError, ValidationError
from app.core.money import nano_to_usd_str, usd_to_nano
from app.core.time_utils import ensure_utc, utc_now, validate_timezone
from app.database.session import get_db
from app.models.entities import (
    AppSettings,
    Budget,
    BudgetReservation,
    ModelConfig,
    Provider,
    RequestLog,
    RoutingSettings,
)
from app.providers.registry import get_provider_adapter
from app.schemas.api import (
    AppSettingsResponse,
    AppSettingsUpdateRequest,
    BudgetCreateRequest,
    BudgetResponse,
    BudgetUpdateRequest,
    DailySpendPoint,
    DemoActionResponse,
    DistributionSlice,
    GenerateRequest,
    GenerateResponse,
    ModelCreateRequest,
    ModelResponse,
    ModelUpdateRequest,
    PaginatedRequestsResponse,
    ProviderResponse,
    ProviderTestResponse,
    ProviderUpdateRequest,
    RequestLogDetail,
    RoutingSettingsResponse,
    RoutingSettingsUpdateRequest,
    UsageSummaryResponse,
)
from app.services.analytics import (
    get_daily_usage,
    get_model_distribution,
    get_usage_summary,
    serialize_budget,
    serialize_request_item,
)
from app.services.gateway import GatewayService
from app.services.seed import reset_demo_data, seed_demo_data

router = APIRouter(prefix="/api/v1", dependencies=[Depends(verify_optional_api_key)])


def _resolve_mode(db: Session, mode_param: str | None) -> bool:
    if mode_param == "demo":
        return True
    if mode_param == "real":
        return False
    app_settings = db.get(AppSettings, 1)
    return bool(app_settings.demo_mode) if app_settings else True


def _serialize_provider(p: Provider, model_count: int) -> ProviderResponse:
    adapter = get_provider_adapter(
        p.provider_type, base_url=p.base_url, timeout_seconds=p.timeout_seconds
    )
    if p.provider_type == "openai":
        creds = "env:OPENAI_API_KEY"
    elif p.provider_type == "ollama":
        creds = "local_daemon"
    else:
        creds = "none"
    return ProviderResponse(
        id=p.id,
        name=p.name,
        provider_type=p.provider_type,
        base_url=p.base_url,
        is_local=p.is_local,
        enabled=p.enabled,
        configured=adapter.is_configured(),
        credentials_source=creds,
        timeout_seconds=p.timeout_seconds,
        connection_status=p.connection_status,
        last_checked_at=ensure_utc(p.last_checked_at) if p.last_checked_at else None,
        last_error=p.last_error,
        model_count=model_count,
    )


def _serialize_model(m: ModelConfig) -> ModelResponse:
    return ModelResponse(
        id=m.id,
        provider_id=m.provider_id,
        provider_name=m.provider.name if m.provider else m.provider_id,
        provider_type=m.provider.provider_type if m.provider else "unknown",
        model_name=m.model_name,
        display_name=m.display_name,
        tier=m.tier,
        is_local=m.is_local,
        enabled=m.enabled,
        pricing_known=m.pricing_known,
        input_cost_per_1m_usd=nano_to_usd_str(m.input_cost_per_1m_nano_usd, places=4),
        output_cost_per_1m_usd=nano_to_usd_str(m.output_cost_per_1m_nano_usd, places=4),
        context_window=m.context_window,
        max_output_tokens=m.max_output_tokens,
        is_demo_model=m.is_demo_model,
    )


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------


@router.post("/generate", response_model=GenerateResponse, tags=["Gateway"])
async def generate(payload: GenerateRequest, db: Session = Depends(get_db)) -> GenerateResponse:
    service = GatewayService()
    return await service.generate(db, payload)


# ---------------------------------------------------------------------------
# Usage & Analytics
# ---------------------------------------------------------------------------


@router.get("/usage/summary", response_model=UsageSummaryResponse, tags=["Analytics"])
def usage_summary(
    mode: str | None = Query(default=None, pattern="^(demo|real)$"),
    db: Session = Depends(get_db),
) -> UsageSummaryResponse:
    is_demo = _resolve_mode(db, mode)
    return get_usage_summary(db, is_demo=is_demo)


@router.get("/usage/daily", response_model=list[DailySpendPoint], tags=["Analytics"])
def usage_daily(
    days: int = Query(default=7, ge=1, le=90),
    mode: str | None = Query(default=None, pattern="^(demo|real)$"),
    db: Session = Depends(get_db),
) -> list[DailySpendPoint]:
    is_demo = _resolve_mode(db, mode)
    return get_daily_usage(db, is_demo=is_demo, days=days)


@router.get("/usage/distribution", response_model=list[DistributionSlice], tags=["Analytics"])
def usage_distribution(
    mode: str | None = Query(default=None, pattern="^(demo|real)$"),
    db: Session = Depends(get_db),
) -> list[DistributionSlice]:
    is_demo = _resolve_mode(db, mode)
    return get_model_distribution(db, is_demo=is_demo)


# ---------------------------------------------------------------------------
# Request History
# ---------------------------------------------------------------------------


@router.get("/requests", response_model=PaginatedRequestsResponse, tags=["Requests"])
def list_requests(
    mode: str | None = Query(default=None, pattern="^(demo|real)$"),
    search: str | None = Query(default=None, max_length=120),
    provider: str | None = Query(default=None, max_length=64),
    model: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status", max_length=32),
    date_from: str | None = Query(default=None, description="ISO date YYYY-MM-DD"),
    date_to: str | None = Query(default=None, description="ISO date YYYY-MM-DD"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedRequestsResponse:
    is_demo = _resolve_mode(db, mode)
    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    usd_to_inr = Decimal(str(app_settings.usd_to_inr_rate))

    filters = [RequestLog.is_demo == is_demo]
    if provider:
        filters.append(RequestLog.provider_name == provider)
    if model:
        filters.append(RequestLog.model_name == model)
    if status_filter:
        filters.append(RequestLog.status == status_filter)
    if search:
        like = f"%{search.strip()}%"
        filters.append(
            or_(
                RequestLog.id.ilike(like),
                RequestLog.model_name.ilike(like),
                RequestLog.provider_name.ilike(like),
                RequestLog.routing_reason.ilike(like),
            )
        )
    if date_from:
        try:
            start_dt = datetime.fromisoformat(f"{date_from}T00:00:00+00:00")
            filters.append(RequestLog.created_at >= start_dt)
        except ValueError as exc:
            raise ValidationError("Invalid date_from format; expected YYYY-MM-DD.") from exc
    if date_to:
        try:
            end_dt = datetime.fromisoformat(f"{date_to}T23:59:59.999999+00:00")
            filters.append(RequestLog.created_at <= end_dt)
        except ValueError as exc:
            raise ValidationError("Invalid date_to format; expected YYYY-MM-DD.") from exc

    total = db.scalar(select(func.count(RequestLog.id)).where(*filters)) or 0
    rows = list(
        db.scalars(
            select(RequestLog)
            .where(*filters)
            .order_by(RequestLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    total_pages = max(1, ceil(total / page_size)) if total else 1
    return PaginatedRequestsResponse(
        items=[serialize_request_item(r, usd_to_inr) for r in rows],
        total=int(total),
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        is_demo=is_demo,
    )


@router.get("/requests/{request_id}", response_model=RequestLogDetail, tags=["Requests"])
def get_request_detail(request_id: str, db: Session = Depends(get_db)) -> RequestLogDetail:
    row = db.get(RequestLog, request_id)
    if row is None:
        raise NotFoundError(f"Request '{request_id}' not found.")
    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    usd_to_inr = Decimal(str(app_settings.usd_to_inr_rate))
    base = serialize_request_item(row, usd_to_inr)
    reservations = list(
        db.scalars(
            select(BudgetReservation).where(BudgetReservation.request_id == request_id)
        ).all()
    )
    return RequestLogDetail(
        **base.model_dump(),
        prompt_text=row.prompt_text if row.prompt_stored else None,
        response_text=row.response_text if row.prompt_stored else None,
        reservations=[
            {
                "id": res.id,
                "budget_id": res.budget_id,
                "period_key": res.period_key,
                "state": res.state,
                "reserved_usd": nano_to_usd_str(res.reserved_nano_usd),
                "settled_usd": nano_to_usd_str(res.settled_nano_usd),
            }
            for res in reservations
        ],
    )


# ---------------------------------------------------------------------------
# Budgets
# ---------------------------------------------------------------------------


@router.get("/budgets", response_model=list[BudgetResponse], tags=["Budgets"])
def list_budgets(
    mode: str | None = Query(default=None, pattern="^(demo|real)$"),
    db: Session = Depends(get_db),
) -> list[BudgetResponse]:
    is_demo = _resolve_mode(db, mode)
    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    usd_to_inr = Decimal(str(app_settings.usd_to_inr_rate))
    budgets = list(
        db.scalars(
            select(Budget)
            .where(Budget.is_demo == is_demo)
            .order_by(Budget.period.asc(), Budget.created_at.asc())
        ).all()
    )
    return [serialize_budget(compute_budget_utilization(db, b), usd_to_inr) for b in budgets]


@router.post(
    "/budgets",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Budgets"],
)
def create_budget(payload: BudgetCreateRequest, db: Session = Depends(get_db)) -> BudgetResponse:
    try:
        validate_timezone(payload.timezone)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc

    budget = Budget(
        name=payload.name,
        period=payload.period,
        limit_nano_usd=usd_to_nano(payload.limit_usd),
        warning_threshold_pct=payload.warning_threshold_pct,
        timezone=payload.timezone,
        exceeded_action=payload.exceeded_action,
        strict_mode=payload.strict_mode,
        enabled=payload.enabled,
        is_demo=payload.is_demo,
    )
    db.add(budget)
    db.commit()
    db.refresh(budget)

    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    return serialize_budget(
        compute_budget_utilization(db, budget), Decimal(str(app_settings.usd_to_inr_rate))
    )


@router.patch("/budgets/{budget_id}", response_model=BudgetResponse, tags=["Budgets"])
def update_budget(
    budget_id: str,
    payload: BudgetUpdateRequest,
    db: Session = Depends(get_db),
) -> BudgetResponse:
    budget = db.get(Budget, budget_id)
    if budget is None:
        raise NotFoundError(f"Budget '{budget_id}' not found.")

    if payload.timezone is not None:
        try:
            validate_timezone(payload.timezone)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        budget.timezone = payload.timezone
    if payload.name is not None:
        budget.name = payload.name
    if payload.limit_usd is not None:
        budget.limit_nano_usd = usd_to_nano(payload.limit_usd)
    if payload.warning_threshold_pct is not None:
        budget.warning_threshold_pct = payload.warning_threshold_pct
    if payload.exceeded_action is not None:
        budget.exceeded_action = payload.exceeded_action
    if payload.strict_mode is not None:
        budget.strict_mode = payload.strict_mode
    if payload.enabled is not None:
        budget.enabled = payload.enabled

    budget.updated_at = utc_now()
    db.commit()
    db.refresh(budget)

    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    return serialize_budget(
        compute_budget_utilization(db, budget), Decimal(str(app_settings.usd_to_inr_rate))
    )


@router.delete(
    "/budgets/{budget_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Budgets"],
)
def delete_budget(budget_id: str, db: Session = Depends(get_db)) -> None:
    budget = db.get(Budget, budget_id)
    if budget is None:
        raise NotFoundError(f"Budget '{budget_id}' not found.")
    db.delete(budget)
    db.commit()


# ---------------------------------------------------------------------------
# Providers & Models
# ---------------------------------------------------------------------------


@router.get("/providers", response_model=list[ProviderResponse], tags=["Providers"])
def list_providers(db: Session = Depends(get_db)) -> list[ProviderResponse]:
    providers = list(db.scalars(select(Provider).order_by(Provider.created_at.asc())).all())
    counts = dict(
        db.execute(
            select(ModelConfig.provider_id, func.count(ModelConfig.id)).group_by(
                ModelConfig.provider_id
            )
        ).all()
    )
    return [_serialize_provider(p, int(counts.get(p.id, 0))) for p in providers]


@router.patch("/providers/{provider_id}", response_model=ProviderResponse, tags=["Providers"])
def update_provider(
    provider_id: str,
    payload: ProviderUpdateRequest,
    db: Session = Depends(get_db),
) -> ProviderResponse:
    provider = db.get(Provider, provider_id)
    if provider is None:
        raise NotFoundError(f"Provider '{provider_id}' not found.")
    if payload.base_url is not None:
        provider.base_url = payload.base_url.strip() or None
    if payload.enabled is not None:
        provider.enabled = payload.enabled
    if payload.timeout_seconds is not None:
        provider.timeout_seconds = payload.timeout_seconds
    provider.updated_at = utc_now()
    db.commit()
    db.refresh(provider)
    count = (
        db.scalar(select(func.count(ModelConfig.id)).where(ModelConfig.provider_id == provider.id))
        or 0
    )
    return _serialize_provider(provider, int(count))


@router.post(
    "/providers/{provider_id}/test",
    response_model=ProviderTestResponse,
    tags=["Providers"],
)
async def test_provider_connection(
    provider_id: str,
    db: Session = Depends(get_db),
) -> ProviderTestResponse:
    provider = db.get(Provider, provider_id)
    if provider is None:
        raise NotFoundError(f"Provider '{provider_id}' not found.")

    adapter = get_provider_adapter(
        provider.provider_type,
        base_url=provider.base_url,
        timeout_seconds=min(provider.timeout_seconds, 10.0),
    )
    result = await adapter.test_connection(base_url=provider.base_url, timeout_seconds=10.0)
    provider.connection_status = result.status
    provider.last_checked_at = utc_now()
    provider.last_error = None if result.connected else result.message[:500]
    db.commit()

    return ProviderTestResponse(
        provider_id=provider.id,
        connected=result.connected,
        status=result.status,
        message=result.message,
        latency_ms=result.latency_ms,
        available_models=result.available_models,
    )


@router.get("/models", response_model=list[ModelResponse], tags=["Models"])
def list_models(
    include_demo: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> list[ModelResponse]:
    stmt = (
        select(ModelConfig)
        .options(joinedload(ModelConfig.provider))
        .order_by(
            ModelConfig.is_demo_model.desc(),
            ModelConfig.is_local.desc(),
            ModelConfig.model_name.asc(),
        )
    )
    if not include_demo:
        stmt = stmt.where(ModelConfig.is_demo_model.is_(False))
    models = list(db.scalars(stmt).all())
    return [_serialize_model(m) for m in models]


@router.post(
    "/models",
    response_model=ModelResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Models"],
)
def create_model(payload: ModelCreateRequest, db: Session = Depends(get_db)) -> ModelResponse:
    provider = db.get(Provider, payload.provider_id)
    if provider is None:
        raise NotFoundError(f"Provider '{payload.provider_id}' not found.")

    existing = db.scalar(
        select(ModelConfig).where(
            ModelConfig.provider_id == payload.provider_id,
            ModelConfig.model_name == payload.model_name,
        )
    )
    if existing is not None:
        raise ValidationError(
            f"Model '{payload.model_name}' already exists for provider '{provider.name}'."
        )

    model = ModelConfig(
        provider_id=payload.provider_id,
        model_name=payload.model_name.strip(),
        display_name=payload.display_name.strip(),
        tier=payload.tier,
        is_local=payload.is_local,
        enabled=payload.enabled,
        pricing_known=payload.pricing_known,
        input_cost_per_1m_nano_usd=(
            0 if payload.is_local else usd_to_nano(payload.input_cost_per_1m_usd)
        ),
        output_cost_per_1m_nano_usd=(
            0 if payload.is_local else usd_to_nano(payload.output_cost_per_1m_usd)
        ),
        context_window=payload.context_window,
        max_output_tokens=payload.max_output_tokens,
        is_demo_model=provider.provider_type == "mock",
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    model_loaded = db.scalar(
        select(ModelConfig)
        .options(joinedload(ModelConfig.provider))
        .where(ModelConfig.id == model.id)
    )
    assert model_loaded is not None
    return _serialize_model(model_loaded)


@router.patch("/models/{model_id}", response_model=ModelResponse, tags=["Models"])
def update_model(
    model_id: str,
    payload: ModelUpdateRequest,
    db: Session = Depends(get_db),
) -> ModelResponse:
    model = db.scalar(
        select(ModelConfig)
        .options(joinedload(ModelConfig.provider))
        .where(ModelConfig.id == model_id)
    )
    if model is None:
        raise NotFoundError(f"Model '{model_id}' not found.")

    if payload.display_name is not None:
        model.display_name = payload.display_name
    if payload.tier is not None:
        model.tier = payload.tier
    if payload.enabled is not None:
        model.enabled = payload.enabled
    if payload.pricing_known is not None:
        model.pricing_known = payload.pricing_known
    if payload.input_cost_per_1m_usd is not None:
        model.input_cost_per_1m_nano_usd = usd_to_nano(payload.input_cost_per_1m_usd)
    if payload.output_cost_per_1m_usd is not None:
        model.output_cost_per_1m_nano_usd = usd_to_nano(payload.output_cost_per_1m_usd)
    if payload.max_output_tokens is not None:
        model.max_output_tokens = payload.max_output_tokens

    model.updated_at = utc_now()
    db.commit()
    db.refresh(model)
    return _serialize_model(model)


# ---------------------------------------------------------------------------
# Routing & App Settings
# ---------------------------------------------------------------------------


@router.get("/routing", response_model=RoutingSettingsResponse, tags=["Routing"])
def get_routing_settings(db: Session = Depends(get_db)) -> RoutingSettingsResponse:
    row = db.get(RoutingSettings, 1)
    assert row is not None
    return RoutingSettingsResponse(
        default_policy=row.default_policy,  # type: ignore[arg-type]
        local_only_global=row.local_only_global,
        fallback_to_local=row.fallback_to_local,
        strict_budget_mode=row.strict_budget_mode,
        preferred_local_model=row.preferred_local_model,
        preferred_cloud_model=row.preferred_cloud_model,
        updated_at=ensure_utc(row.updated_at),
    )


@router.put("/routing", response_model=RoutingSettingsResponse, tags=["Routing"])
def update_routing_settings(
    payload: RoutingSettingsUpdateRequest,
    db: Session = Depends(get_db),
) -> RoutingSettingsResponse:
    row = db.get(RoutingSettings, 1)
    assert row is not None
    if payload.default_policy is not None:
        row.default_policy = payload.default_policy
    if payload.local_only_global is not None:
        row.local_only_global = payload.local_only_global
    if payload.fallback_to_local is not None:
        row.fallback_to_local = payload.fallback_to_local
    if payload.strict_budget_mode is not None:
        row.strict_budget_mode = payload.strict_budget_mode
    if payload.preferred_local_model is not None:
        row.preferred_local_model = payload.preferred_local_model or None
    if payload.preferred_cloud_model is not None:
        row.preferred_cloud_model = payload.preferred_cloud_model or None
    row.updated_at = utc_now()
    db.commit()
    db.refresh(row)
    return get_routing_settings(db)


@router.get("/settings", response_model=AppSettingsResponse, tags=["Settings"])
def get_app_settings(db: Session = Depends(get_db)) -> AppSettingsResponse:
    row = db.get(AppSettings, 1)
    assert row is not None
    return AppSettingsResponse(
        display_currency=row.display_currency,  # type: ignore[arg-type]
        usd_to_inr_rate=str(Decimal(str(row.usd_to_inr_rate)).quantize(Decimal("0.01"))),
        exchange_rate_updated_at=ensure_utc(row.exchange_rate_updated_at),
        exchange_rate_source=row.exchange_rate_source,
        exchange_rate_is_estimate=True,
        demo_mode=row.demo_mode,
        store_prompt_content=row.store_prompt_content,
        retention_days=row.retention_days,
        timezone=row.timezone,
        theme=row.theme,
        updated_at=ensure_utc(row.updated_at),
    )


@router.put("/settings", response_model=AppSettingsResponse, tags=["Settings"])
def update_app_settings(
    payload: AppSettingsUpdateRequest,
    db: Session = Depends(get_db),
) -> AppSettingsResponse:
    row = db.get(AppSettings, 1)
    assert row is not None
    if payload.timezone is not None:
        try:
            validate_timezone(payload.timezone)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        row.timezone = payload.timezone
    if payload.display_currency is not None:
        row.display_currency = payload.display_currency
    if payload.usd_to_inr_rate is not None:
        row.usd_to_inr_rate = payload.usd_to_inr_rate.quantize(Decimal("0.0001"))
        row.exchange_rate_updated_at = utc_now()
        row.exchange_rate_source = "manual_estimate"
    if payload.demo_mode is not None:
        row.demo_mode = payload.demo_mode
    if payload.store_prompt_content is not None:
        row.store_prompt_content = payload.store_prompt_content
    if payload.retention_days is not None:
        row.retention_days = payload.retention_days
    if payload.theme is not None:
        row.theme = payload.theme
    row.updated_at = utc_now()
    db.commit()
    db.refresh(row)
    return get_app_settings(db)


# ---------------------------------------------------------------------------
# Demo Data Management
# ---------------------------------------------------------------------------


@router.post("/demo/seed", response_model=DemoActionResponse, tags=["Demo"])
def seed_demo_endpoint(
    reset_first: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> DemoActionResponse:
    reqs, budgets = seed_demo_data(db, force_reset=reset_first)
    return DemoActionResponse(
        status="ok",
        message=f"Demo data ready ({reqs} synthetic requests, {budgets} demo budgets).",
        demo_requests=reqs,
        demo_budgets=budgets,
    )


@router.post("/demo/reset", response_model=DemoActionResponse, tags=["Demo"])
def reset_demo_endpoint(db: Session = Depends(get_db)) -> DemoActionResponse:
    deleted_reqs, _ = reset_demo_data(db)
    return DemoActionResponse(
        status="ok",
        message=f"Cleared {deleted_reqs} synthetic demo request(s). Real-mode data untouched.",
        demo_requests=0,
        demo_budgets=0,
    )
