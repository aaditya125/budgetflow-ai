"""Idempotent system bootstrap, demo data seeding, and isolated demo reset."""

from __future__ import annotations

import hashlib
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.money import calculate_token_cost_nano, usd_to_nano
from app.core.time_utils import get_period_key, utc_now
from app.models.entities import (
    AppSettings,
    Budget,
    BudgetReservation,
    ModelConfig,
    Provider,
    RequestLog,
    RoutingSettings,
)


def ensure_core_defaults(db: Session) -> None:
    """Ensure singleton settings, providers, and default models exist (idempotent)."""
    settings = get_settings()

    if db.get(AppSettings, 1) is None:
        db.add(
            AppSettings(
                id=1,
                display_currency=settings.default_display_currency,
                usd_to_inr_rate=settings.default_usd_to_inr_rate,
                exchange_rate_updated_at=utc_now(),
                exchange_rate_source="manual_estimate",
                demo_mode=settings.demo_mode_default,
                store_prompt_content=settings.store_prompt_content,
                retention_days=90,
                timezone=settings.default_timezone,
                theme="dark",
            )
        )

    if db.get(RoutingSettings, 1) is None:
        db.add(
            RoutingSettings(
                id=1,
                default_policy="local_first",
                local_only_global=False,
                fallback_to_local=True,
                strict_budget_mode=True,
                preferred_local_model="mock-local-fast",
                preferred_cloud_model="mock-cloud-budget",
            )
        )

    # Providers
    providers_spec = [
        {
            "id": "prov_mock",
            "name": "Demo Mock Provider",
            "provider_type": "mock",
            "base_url": None,
            "is_local": False,
            "enabled": True,
            "timeout_seconds": 10.0,
            "connection_status": "connected",
            "last_error": None,
        },
        {
            "id": "prov_ollama",
            "name": "Ollama (Local)",
            "provider_type": "ollama",
            "base_url": settings.ollama_base_url,
            "is_local": True,
            "enabled": True,
            "timeout_seconds": settings.ollama_timeout_seconds,
            "connection_status": "unknown",
            "last_error": None,
        },
        {
            "id": "prov_openai",
            "name": "OpenAI (Hosted)",
            "provider_type": "openai",
            "base_url": settings.openai_base_url,
            "is_local": False,
            "enabled": True,
            "timeout_seconds": settings.openai_timeout_seconds,
            "connection_status": "unknown" if settings.is_openai_configured else "unconfigured",
            "last_error": (
                None if settings.is_openai_configured else "OPENAI_API_KEY not set in environment."
            ),
        },
    ]

    for spec in providers_spec:
        if db.get(Provider, spec["id"]) is None:
            db.add(Provider(**spec))

    db.flush()

    models_spec = [
        # Deterministic Demo / Mock models (isolated to demo mode!)
        {
            "id": "mdl_mock_local",
            "provider_id": "prov_mock",
            "model_name": "mock-local-fast",
            "display_name": "Mock Local Fast (Demo)",
            "tier": "local",
            "is_local": True,
            "enabled": True,
            "pricing_known": True,
            "input_cost_per_1m_nano_usd": 0,
            "output_cost_per_1m_nano_usd": 0,
            "context_window": 32768,
            "max_output_tokens": 4096,
            "is_demo_model": True,
        },
        {
            "id": "mdl_mock_budget",
            "provider_id": "prov_mock",
            "model_name": "mock-cloud-budget",
            "display_name": "Mock Cloud Budget (Demo)",
            "tier": "budget_cloud",
            "is_local": False,
            "enabled": True,
            "pricing_known": True,
            "input_cost_per_1m_nano_usd": usd_to_nano(Decimal("0.15")),
            "output_cost_per_1m_nano_usd": usd_to_nano(Decimal("0.60")),
            "context_window": 128000,
            "max_output_tokens": 8192,
            "is_demo_model": True,
        },
        {
            "id": "mdl_mock_premium",
            "provider_id": "prov_mock",
            "model_name": "mock-cloud-premium",
            "display_name": "Mock Cloud Premium (Demo)",
            "tier": "premium_cloud",
            "is_local": False,
            "enabled": True,
            "pricing_known": True,
            "input_cost_per_1m_nano_usd": usd_to_nano(Decimal("2.50")),
            "output_cost_per_1m_nano_usd": usd_to_nano(Decimal("10.00")),
            "context_window": 128000,
            "max_output_tokens": 8192,
            "is_demo_model": True,
        },
        # Real Ollama local model config
        {
            "id": "mdl_ollama_default",
            "provider_id": "prov_ollama",
            "model_name": settings.ollama_default_model,
            "display_name": f"Ollama · {settings.ollama_default_model}",
            "tier": "local",
            "is_local": True,
            "enabled": True,
            "pricing_known": True,
            "input_cost_per_1m_nano_usd": 0,
            "output_cost_per_1m_nano_usd": 0,
            "context_window": 16384,
            "max_output_tokens": 4096,
            "is_demo_model": False,
        },
        # Real OpenAI hosted model configs (reference rates; editable in UI)
        {
            "id": "mdl_openai_mini",
            "provider_id": "prov_openai",
            "model_name": "gpt-4o-mini",
            "display_name": "GPT-4o mini",
            "tier": "budget_cloud",
            "is_local": False,
            "enabled": True,
            "pricing_known": True,
            "input_cost_per_1m_nano_usd": usd_to_nano(Decimal("0.15")),
            "output_cost_per_1m_nano_usd": usd_to_nano(Decimal("0.60")),
            "context_window": 128000,
            "max_output_tokens": 16384,
            "is_demo_model": False,
        },
        {
            "id": "mdl_openai_4o",
            "provider_id": "prov_openai",
            "model_name": "gpt-4o",
            "display_name": "GPT-4o",
            "tier": "premium_cloud",
            "is_local": False,
            "enabled": True,
            "pricing_known": True,
            "input_cost_per_1m_nano_usd": usd_to_nano(Decimal("2.50")),
            "output_cost_per_1m_nano_usd": usd_to_nano(Decimal("10.00")),
            "context_window": 128000,
            "max_output_tokens": 16384,
            "is_demo_model": False,
        },
    ]

    for spec in models_spec:
        if db.get(ModelConfig, spec["id"]) is None:
            db.add(ModelConfig(**spec))

    # Ensure sensible default REAL budget exists if none yet (never overwrites user edits)
    real_budget_count = db.scalar(
        select(func.count(Budget.id)).where(Budget.is_demo.is_(False))
    ) or 0
    if real_budget_count == 0:
        db.add(
            Budget(
                id="bgt_real_monthly",
                name="Monthly Hosted API Budget",
                period="monthly",
                limit_nano_usd=usd_to_nano(Decimal("10.00")),
                warning_threshold_pct=80,
                timezone=settings.default_timezone,
                exceeded_action="fallback_local",
                strict_mode=True,
                enabled=True,
                is_demo=False,
            )
        )
        db.add(
            Budget(
                id="bgt_real_daily",
                name="Daily Hosted API Guardrail",
                period="daily",
                limit_nano_usd=usd_to_nano(Decimal("1.50")),
                warning_threshold_pct=75,
                timezone=settings.default_timezone,
                exceeded_action="fallback_local",
                strict_mode=True,
                enabled=True,
                is_demo=False,
            )
        )

    db.commit()


def seed_demo_data(db: Session, *, force_reset: bool = False) -> tuple[int, int]:
    """Seed deterministic synthetic demo budgets and request history.

    Demo records are strictly tagged with is_demo=True and never alter real records.
    """
    ensure_core_defaults(db)

    if force_reset:
        reset_demo_data(db)

    existing = db.scalar(select(func.count(RequestLog.id)).where(RequestLog.is_demo.is_(True))) or 0
    existing_budgets = (
        db.scalar(select(func.count(Budget.id)).where(Budget.is_demo.is_(True))) or 0
    )
    if existing > 0 and existing_budgets > 0 and not force_reset:
        return int(existing), int(existing_budgets)

    settings = get_settings()
    app_settings = db.get(AppSettings, 1)
    tz_name = app_settings.timezone if app_settings else settings.default_timezone
    usd_to_inr = app_settings.usd_to_inr_rate if app_settings else settings.default_usd_to_inr_rate

    # Target poster-aligned demo budgets: ~₹1,000 monthly (~$11.83 @ 84.50) and ~₹200 daily
    monthly_limit_usd = (Decimal("1000") / usd_to_inr).quantize(Decimal("0.01"))
    daily_limit_usd = (Decimal("200") / usd_to_inr).quantize(Decimal("0.01"))

    monthly_budget = db.get(Budget, "bgt_demo_monthly")
    if monthly_budget is None:
        monthly_budget = Budget(
            id="bgt_demo_monthly",
            name="Monthly Demo Budget",
            period="monthly",
            limit_nano_usd=usd_to_nano(monthly_limit_usd),
            warning_threshold_pct=75,
            timezone=tz_name,
            exceeded_action="fallback_local",
            strict_mode=True,
            enabled=True,
            is_demo=True,
        )
        db.add(monthly_budget)

    daily_budget = db.get(Budget, "bgt_demo_daily")
    if daily_budget is None:
        daily_budget = Budget(
            id="bgt_demo_daily",
            name="Daily Demo Guardrail",
            period="daily",
            limit_nano_usd=usd_to_nano(daily_limit_usd),
            warning_threshold_pct=80,
            timezone=tz_name,
            exceeded_action="fallback_local",
            strict_mode=True,
            enabled=True,
            is_demo=True,
        )
        db.add(daily_budget)

    db.flush()

    if existing > 0 and not force_reset:
        total_b = db.scalar(select(func.count(Budget.id)).where(Budget.is_demo.is_(True))) or 0
        db.commit()
        return int(existing), int(total_b)

    now = utc_now()
    budget_in_rate = usd_to_nano(Decimal("0.15"))
    budget_out_rate = usd_to_nano(Decimal("0.60"))
    premium_in_rate = usd_to_nano(Decimal("2.50"))
    premium_out_rate = usd_to_nano(Decimal("10.00"))

    # Synthetic 14-day realistic history with ~42% local, ~38% budget cloud, ~20% premium cloud.
    # Total monthly spend lands cleanly around ~65-72% of the ₹1,000 monthly demo budget.
    reasons = {
        "local": "Local-first policy selected local model 'mock-local-fast' to avoid hosted spend.",
        "budget_cloud": (
            "Budget-aware policy selected hosted model 'mock-cloud-budget' "
            "(local fallback armed)."
        ),
        "premium_cloud": (
            "Explicit model selection 'mock-cloud-premium' under cloud_only policy."
        ),
        "fallback": (
            "Budget-aware fallback rerouted request to local model 'mock-local-fast' "
            "after daily guardrail check."
        ),
    }

    created_requests = 0
    # Spread synthetic requests across the last 7 days so charts look rich even on day 1
    # of a month; current-month requests still calibrate the monthly budget cleanly to ~68.4%.
    daily_weights = [1.0, 1.32, 0.78, 1.52, 0.94, 1.18, 0.85]
    for idx in range(96):
        h = int(hashlib.sha256(f"budgetflow-demo-{idx}".encode()).hexdigest()[:8], 16)
        bucket = idx % 7
        weight = daily_weights[bucket % len(daily_weights)]

        hours_ago = (bucket * 24) + (h % 18)
        minutes_ago = h % 59
        ts = now - timedelta(hours=hours_ago, minutes=minutes_ago)
        if ts > now:
            ts = now - timedelta(minutes=10 + (idx * 7) % 300)

        tier_roll = idx % 100
        status = "completed"
        cost_status = "exact"
        error_code = None
        error_message = None

        if tier_roll < 42:
            model_id = "mdl_mock_local"
            model_name = "mock-local-fast"
            tier = "local"
            is_local = True
            policy = "local_first" if tier_roll % 5 != 0 else "budget_aware_fallback"
            reason = reasons["fallback"] if policy == "budget_aware_fallback" else reasons["local"]
            if policy == "budget_aware_fallback":
                status = "fallback_completed"
            in_tok = 90 + (h % 320)
            out_tok = 160 + (h % 380)
            est_cost = 0
            act_cost = 0
            cost_status = "local_no_api_cost"
            latency = 190 + (h % 380)
        elif tier_roll < 80:
            model_id = "mdl_mock_budget"
            model_name = "mock-cloud-budget"
            tier = "budget_cloud"
            is_local = False
            policy = "budget_aware_fallback"
            reason = reasons["budget_cloud"]
            in_tok = int((2800 + (h % 2600)) * weight)
            out_tok = int((1800 + (h % 2100)) * weight)
            act_cost = calculate_token_cost_nano(
                input_tokens=in_tok,
                output_tokens=out_tok,
                input_cost_per_1m_nano_usd=budget_in_rate,
                output_cost_per_1m_nano_usd=budget_out_rate,
            )
            est_cost = int(act_cost * Decimal("1.18"))
            latency = 380 + (h % 520)
        else:
            model_id = "mdl_mock_premium"
            model_name = "mock-cloud-premium"
            tier = "premium_cloud"
            is_local = False
            policy = "cloud_only"
            reason = reasons["premium_cloud"]
            in_tok = int((4200 + (h % 3400)) * weight)
            out_tok = int((2600 + (h % 2400)) * weight)
            act_cost = calculate_token_cost_nano(
                input_tokens=in_tok,
                output_tokens=out_tok,
                input_cost_per_1m_nano_usd=premium_in_rate,
                output_cost_per_1m_nano_usd=premium_out_rate,
            )
            est_cost = int(act_cost * Decimal("1.15"))
            latency = 720 + (h % 980)

        # Include a couple realistic rejected/failed metadata entries for filtering demos
        if idx == 17:
            status = "rejected_budget"
            cost_status = "exact"
            act_cost = 0
            out_tok = 0
            error_code = "budget_exceeded"
            error_message = "Daily demo guardrail prevented an over-budget hosted request."
            latency = 6
        elif idx == 43:
            status = "failed"
            cost_status = "exact"
            act_cost = 0
            out_tok = 0
            error_code = "mock_confirmed_failure"
            error_message = "Simulated upstream 502 error (reservation released)."
            latency = 412

        req_id = f"req_demo_{idx + 1:03d}"
        req = RequestLog(
            id=req_id,
            is_demo=True,
            provider_id="prov_mock",
            provider_name="mock",
            model_id=model_id,
            model_name=model_name,
            model_tier=tier,
            is_local=is_local,
            routing_policy=policy,
            routing_reason=reason,
            input_tokens=in_tok,
            output_tokens=out_tok,
            max_output_tokens=max(out_tok, 512),
            estimated_cost_nano_usd=est_cost,
            actual_cost_nano_usd=act_cost,
            cost_status=cost_status,
            latency_ms=latency,
            status=status,
            error_code=error_code,
            error_message=error_message,
            prompt_stored=False,
            prompt_text=None,
            response_text=None,
            created_at=ts,
        )
        db.add(req)
        db.flush()

        # Reconcile hosted requests against demo monthly & daily budgets
        if not is_local:
            res_state = "released" if status in ("rejected_budget", "failed") else "settled"
            settled_val = 0 if res_state == "released" else act_cost
            db.add(
                BudgetReservation(
                    request_id=req_id,
                    budget_id=monthly_budget.id,
                    period_key=get_period_key("monthly", tz_name, ts),
                    is_demo=True,
                    reserved_nano_usd=est_cost,
                    settled_nano_usd=settled_val,
                    state=res_state,
                    created_at=ts,
                    updated_at=ts,
                )
            )
            if ts.date() == now.date():
                db.add(
                    BudgetReservation(
                        request_id=req_id,
                        budget_id=daily_budget.id,
                        period_key=get_period_key("daily", tz_name, ts),
                        is_demo=True,
                        reserved_nano_usd=est_cost,
                        settled_nano_usd=settled_val,
                        state=res_state,
                        created_at=ts,
                        updated_at=ts,
                    )
                )

        created_requests += 1

    db.flush()

    # Calibrate demo monthly spend cleanly to ~68.4% of the ₹1,000 monthly budget
    # AND keep prior-month chart bars (when seeded early in a month, e.g. Jan 1) balanced.
    target_monthly_nano = int(monthly_budget.limit_nano_usd * Decimal("0.684"))
    month_key = get_period_key("monthly", tz_name, now)
    current_sum = (
        db.scalar(
            select(func.coalesce(func.sum(BudgetReservation.settled_nano_usd), 0)).where(
                BudgetReservation.budget_id == monthly_budget.id,
                BudgetReservation.period_key == month_key,
                BudgetReservation.state == "settled",
            )
        )
        or 0
    )
    if current_sum > 0:
        month_ratio = Decimal(target_monthly_nano) / Decimal(current_sum)
        # Keep prior-month chart bars on a realistic daily scale (~₹55-₹155/day)
        prior_rows_sum = (
            db.scalar(
                select(func.coalesce(func.sum(RequestLog.actual_cost_nano_usd), 0)).where(
                    RequestLog.is_demo.is_(True),
                    RequestLog.is_local.is_(False),
                    RequestLog.status == "completed",
                )
            )
            or 0
        )
        prior_only = max(0, int(prior_rows_sum) - int(current_sum))
        if prior_only > 0:
            # Target ~₹95/day * 6 prior days = ~₹570 in USD
            target_prior_nano = int(
                (Decimal("570") / usd_to_inr) * Decimal("1000000000")
            )
            prior_ratio = Decimal(target_prior_nano) / Decimal(prior_only)
        else:
            prior_ratio = month_ratio
        demo_reqs = list(
            db.scalars(
                select(RequestLog).where(
                    RequestLog.is_demo.is_(True),
                    RequestLog.is_local.is_(False),
                    RequestLog.status == "completed",
                )
            ).all()
        )
        req_period_map: dict[str, str] = {}
        for r in demo_reqs:
            pk = get_period_key("monthly", tz_name, r.created_at)
            req_period_map[r.id] = pk
            ratio = month_ratio if pk == month_key else prior_ratio
            r.actual_cost_nano_usd = int(Decimal(r.actual_cost_nano_usd) * ratio)
            r.estimated_cost_nano_usd = int(Decimal(r.estimated_cost_nano_usd) * ratio)
        demo_res = list(
            db.scalars(
                select(BudgetReservation).where(
                    BudgetReservation.is_demo.is_(True),
                    BudgetReservation.state == "settled",
                )
            ).all()
        )
        for res in demo_res:
            pk = req_period_map.get(res.request_id, res.period_key)
            ratio = month_ratio if pk == month_key else prior_ratio
            res.settled_nano_usd = int(Decimal(res.settled_nano_usd) * ratio)
            res.reserved_nano_usd = int(Decimal(res.reserved_nano_usd) * ratio)

    db.commit()
    total_budgets = (
        db.scalar(select(func.count(Budget.id)).where(Budget.is_demo.is_(True))) or 0
    )
    return created_requests, int(total_budgets)


def reset_demo_data(db: Session) -> tuple[int, int]:
    """Delete ONLY synthetic demo requests, reservations, and budgets.

    Real-mode records (is_demo=False) are strictly untouched.
    """
    deleted_res = db.execute(
        delete(BudgetReservation).where(BudgetReservation.is_demo.is_(True))
    ).rowcount
    deleted_reqs = db.execute(delete(RequestLog).where(RequestLog.is_demo.is_(True))).rowcount
    db.execute(delete(Budget).where(Budget.is_demo.is_(True)))
    db.commit()
    return int(deleted_reqs or 0), int(deleted_res or 0)
