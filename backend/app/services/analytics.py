"""Usage analytics, dashboard aggregations, and request serialization."""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.budgets.engine import BudgetEngine
from app.core.money import nano_to_inr_str, nano_to_usd_str
from app.core.time_utils import ensure_utc, get_period_bounds_utc, utc_now, validate_timezone
from app.models.entities import AppSettings, Budget, Provider, RequestLog
from app.schemas.api import (
    BudgetResponse,
    BudgetWarningItem,
    DailySpendPoint,
    DistributionSlice,
    RequestLogItem,
    UsageSummaryResponse,
)


def serialize_request_item(row: RequestLog, usd_to_inr: Decimal) -> RequestLogItem:
    return RequestLogItem(
        id=row.id,
        is_demo=row.is_demo,
        provider_name=row.provider_name,
        model_name=row.model_name,
        model_tier=row.model_tier,
        is_local=row.is_local,
        routing_policy=row.routing_policy,
        routing_reason=row.routing_reason,
        input_tokens=row.input_tokens,
        output_tokens=row.output_tokens,
        max_output_tokens=row.max_output_tokens,
        estimated_cost_usd=nano_to_usd_str(row.estimated_cost_nano_usd),
        actual_cost_usd=nano_to_usd_str(row.actual_cost_nano_usd),
        actual_cost_inr_estimate=nano_to_inr_str(row.actual_cost_nano_usd, usd_to_inr),
        cost_status=row.cost_status,
        latency_ms=row.latency_ms,
        status=row.status,
        error_code=row.error_code,
        error_message=row.error_message,
        prompt_stored=row.prompt_stored,
        created_at=ensure_utc(row.created_at),
    )


def serialize_budget(util, usd_to_inr: Decimal) -> BudgetResponse:
    b: Budget = util.budget
    return BudgetResponse(
        id=b.id,
        name=b.name,
        period=b.period,
        period_key=util.period_key,
        limit_usd=nano_to_usd_str(b.limit_nano_usd, places=2),
        limit_inr_estimate=nano_to_inr_str(b.limit_nano_usd, usd_to_inr),
        settled_usd=nano_to_usd_str(util.settled_nano_usd),
        reserved_usd=nano_to_usd_str(util.reserved_nano_usd),
        uncertain_held_usd=nano_to_usd_str(util.uncertain_held_nano_usd),
        committed_usd=nano_to_usd_str(util.committed_nano_usd),
        remaining_usd=nano_to_usd_str(util.remaining_nano_usd),
        remaining_inr_estimate=nano_to_inr_str(util.remaining_nano_usd, usd_to_inr),
        utilization_pct=util.utilization_pct,
        warning_threshold_pct=b.warning_threshold_pct,
        status=util.status,
        timezone=b.timezone,
        exceeded_action=b.exceeded_action,
        strict_mode=b.strict_mode,
        enabled=b.enabled,
        is_demo=b.is_demo,
        updated_at=ensure_utc(b.updated_at),
    )


def get_usage_summary(db: Session, *, is_demo: bool) -> UsageSummaryResponse:
    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    usd_to_inr = Decimal(str(app_settings.usd_to_inr_rate))
    tz_name = app_settings.timezone

    now = utc_now()
    month_start, month_end = get_period_bounds_utc("monthly", tz_name, now)
    day_start, day_end = get_period_bounds_utc("daily", tz_name, now)

    month_rows = list(
        db.scalars(
            select(RequestLog).where(
                RequestLog.is_demo == is_demo,
                RequestLog.created_at >= month_start,
                RequestLog.created_at < month_end,
            )
        ).all()
    )

    total_requests = len(month_rows)
    local_requests = sum(1 for r in month_rows if r.is_local)
    hosted_requests = total_requests - local_requests
    rejected_requests = sum(
        1 for r in month_rows if r.status in ("rejected_budget", "rejected_strict")
    )
    failed_requests = sum(1 for r in month_rows if r.status in ("failed", "uncertain"))
    total_input = sum(r.input_tokens for r in month_rows)
    total_output = sum(r.output_tokens for r in month_rows)
    avg_latency = (
        int(sum(r.latency_ms for r in month_rows) / total_requests) if total_requests else 0
    )
    monthly_spend_nano = sum(
        r.actual_cost_nano_usd
        for r in month_rows
        if not r.is_local and r.status in ("completed", "fallback_completed", "uncertain")
    )
    daily_spend_nano = sum(
        r.actual_cost_nano_usd
        for r in month_rows
        if not r.is_local
        and r.status in ("completed", "fallback_completed", "uncertain")
        and day_start <= ensure_utc(r.created_at) < day_end
    )

    engine = BudgetEngine()
    utils = engine.get_utilizations(db, is_demo=is_demo)
    monthly_utils = [u for u in utils if u.budget.period == "monthly"]
    if monthly_utils:
        primary_budget_limit = sum(u.budget.limit_nano_usd for u in monthly_utils)
        primary_committed = sum(u.committed_nano_usd for u in monthly_utils)
        monthly_spend_nano = max(monthly_spend_nano, sum(u.settled_nano_usd for u in monthly_utils))
        remaining_nano = max(0, primary_budget_limit - primary_committed)
        util_pct = (
            round((primary_committed / primary_budget_limit) * 100.0, 2)
            if primary_budget_limit > 0
            else 0.0
        )
    else:
        primary_budget_limit = 0
        remaining_nano = 0
        util_pct = 0.0

    warnings: list[BudgetWarningItem] = []
    for u in utils:
        if u.status in ("warning", "exceeded"):
            msg = (
                f"{u.budget.name} ({u.period_key}) has reached {u.utilization_pct:.1f}% "
                f"(remaining: ${nano_to_usd_str(u.remaining_nano_usd, places=4)})."
            )
            warnings.append(
                BudgetWarningItem(
                    budget_id=u.budget.id,
                    name=u.budget.name,
                    period=u.budget.period,
                    status=u.status,
                    utilization_pct=u.utilization_pct,
                    message=msg,
                )
            )

    recent_rows = list(
        db.scalars(
            select(RequestLog)
            .where(RequestLog.is_demo == is_demo)
            .order_by(RequestLog.created_at.desc())
            .limit(8)
        ).all()
    )

    providers = list(db.scalars(select(Provider)).all())
    providers_online = sum(1 for p in providers if p.connection_status == "connected" and p.enabled)

    return UsageSummaryResponse(
        is_demo=is_demo,
        period="This month",
        timezone=tz_name,
        display_currency=app_settings.display_currency,  # type: ignore[arg-type]
        usd_to_inr_rate=str(usd_to_inr),
        exchange_rate_updated_at=ensure_utc(app_settings.exchange_rate_updated_at),
        exchange_rate_is_estimate=True,
        monthly_spend_usd=nano_to_usd_str(monthly_spend_nano, places=4),
        monthly_spend_inr_estimate=nano_to_inr_str(monthly_spend_nano, usd_to_inr),
        monthly_budget_usd=nano_to_usd_str(primary_budget_limit, places=2),
        monthly_budget_inr_estimate=nano_to_inr_str(primary_budget_limit, usd_to_inr),
        remaining_budget_usd=nano_to_usd_str(remaining_nano, places=4),
        remaining_budget_inr_estimate=nano_to_inr_str(remaining_nano, usd_to_inr),
        budget_utilization_pct=util_pct,
        daily_spend_usd=nano_to_usd_str(daily_spend_nano, places=4),
        daily_spend_inr_estimate=nano_to_inr_str(daily_spend_nano, usd_to_inr),
        total_requests=total_requests,
        local_requests=local_requests,
        hosted_requests=hosted_requests,
        rejected_requests=rejected_requests,
        failed_requests=failed_requests,
        local_request_pct=round((local_requests / total_requests) * 100.0, 1)
        if total_requests
        else 0.0,
        total_input_tokens=total_input,
        total_output_tokens=total_output,
        avg_latency_ms=avg_latency,
        warnings=warnings,
        recent_requests=[serialize_request_item(r, usd_to_inr) for r in recent_rows],
        providers_online=providers_online,
        providers_total=len(providers),
    )


def get_daily_usage(db: Session, *, is_demo: bool, days: int = 7) -> list[DailySpendPoint]:
    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    usd_to_inr = Decimal(str(app_settings.usd_to_inr_rate))
    tz = validate_timezone(app_settings.timezone)
    local_today = ensure_utc(utc_now()).astimezone(tz).date()

    start_date = local_today - timedelta(days=days - 1)
    start_utc = datetime.combine(start_date, datetime.min.time(), tzinfo=tz).astimezone(
        ensure_utc(utc_now()).tzinfo
    )

    rows = list(
        db.scalars(
            select(RequestLog).where(
                RequestLog.is_demo == is_demo,
                RequestLog.created_at >= start_utc,
            )
        ).all()
    )

    buckets: dict[str, dict[str, int]] = {}
    for i in range(days):
        d = start_date + timedelta(days=i)
        buckets[d.isoformat()] = {
            "cost": 0,
            "requests": 0,
            "local": 0,
            "hosted": 0,
            "in_tok": 0,
            "out_tok": 0,
        }

    for r in rows:
        key = ensure_utc(r.created_at).astimezone(tz).date().isoformat()
        if key not in buckets:
            continue
        b = buckets[key]
        b["requests"] += 1
        b["in_tok"] += r.input_tokens
        b["out_tok"] += r.output_tokens
        if r.is_local:
            b["local"] += 1
        else:
            b["hosted"] += 1
            if r.status in ("completed", "fallback_completed", "uncertain"):
                b["cost"] += r.actual_cost_nano_usd

    points: list[DailySpendPoint] = []
    for i in range(days):
        d = start_date + timedelta(days=i)
        b = buckets[d.isoformat()]
        points.append(
            DailySpendPoint(
                date=d.isoformat(),
                label=d.strftime("%a %d") if days > 7 else d.strftime("%a"),
                hosted_cost_usd=nano_to_usd_str(b["cost"], places=4),
                hosted_cost_inr_estimate=nano_to_inr_str(b["cost"], usd_to_inr),
                requests=b["requests"],
                local_requests=b["local"],
                hosted_requests=b["hosted"],
                input_tokens=b["in_tok"],
                output_tokens=b["out_tok"],
            )
        )
    return points


def get_model_distribution(db: Session, *, is_demo: bool) -> list[DistributionSlice]:
    app_settings = db.get(AppSettings, 1)
    assert app_settings is not None
    usd_to_inr = Decimal(str(app_settings.usd_to_inr_rate))

    rows = db.execute(
        select(
            RequestLog.model_tier,
            func.count(RequestLog.id),
            func.coalesce(func.sum(RequestLog.actual_cost_nano_usd), 0),
        )
        .where(RequestLog.is_demo == is_demo)
        .group_by(RequestLog.model_tier)
    ).all()

    labels = {
        "local": "Local Model",
        "budget_cloud": "Budget Cloud",
        "premium_cloud": "Premium Cloud",
    }
    total = sum(int(count) for _, count, _ in rows) or 1
    result: list[DistributionSlice] = []
    order = {"local": 0, "budget_cloud": 1, "premium_cloud": 2}
    for tier, count, cost_sum in sorted(rows, key=lambda x: order.get(x[0], 99)):
        cnt = int(count)
        cost_int = int(cost_sum)
        result.append(
            DistributionSlice(
                key=tier,
                label=labels.get(tier, tier),
                requests=cnt,
                percentage=round((cnt / total) * 100.0, 1),
                cost_usd=nano_to_usd_str(cost_int, places=4),
                cost_inr_estimate=nano_to_inr_str(cost_int, usd_to_inr),
            )
        )
    return result
