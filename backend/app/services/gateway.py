"""Core gateway orchestration: route -> reserve atomically -> invoke -> reconcile."""

from __future__ import annotations

import logging
from decimal import Decimal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.budgets.engine import BudgetEngine, raise_budget_exceeded
from app.budgets.reservations import (
    hold_reservations_uncertain,
    release_reservations,
    settle_reservations,
)
from app.core.exceptions import ProviderError, RoutingError
from app.core.money import (
    calculate_token_cost_nano,
    nano_to_inr_str,
    nano_to_usd_str,
)
from app.core.time_utils import utc_now
from app.models.entities import AppSettings, ModelConfig, RequestLog, RoutingSettings
from app.providers.base import GenerationRequest, ProviderAdapter
from app.providers.registry import get_provider_adapter
from app.routing.router import ModelRouter
from app.schemas.api import GenerateRequest, GenerateResponse, TokenUsageSchema

logger = logging.getLogger(__name__)


class GatewayService:
    """Executes AI generation requests with strict budget enforcement and routing logs."""

    def __init__(
        self,
        *,
        router: ModelRouter | None = None,
        budget_engine: BudgetEngine | None = None,
        adapter_override: ProviderAdapter | None = None,
    ) -> None:
        self.router = router or ModelRouter()
        self.budget_engine = budget_engine or BudgetEngine()
        self.adapter_override = adapter_override

    async def generate(self, db: Session, payload: GenerateRequest) -> GenerateResponse:
        app_settings = db.get(AppSettings, 1)
        routing_settings = db.get(RoutingSettings, 1)
        if app_settings is None or routing_settings is None:
            raise RuntimeError("Gateway settings are not initialized.")

        is_demo = app_settings.demo_mode if payload.demo is None else payload.demo
        policy = payload.routing or routing_settings.default_policy
        usd_to_inr = Decimal(str(app_settings.usd_to_inr_rate))
        store_content = bool(app_settings.store_prompt_content)

        # Step 1: Select initial eligible model according to routing policy
        candidate = self.router.select_model(
            db,
            policy=policy,
            is_demo=is_demo,
            routing_settings=routing_settings,
            prompt=payload.prompt,
            system_prompt=payload.system_prompt,
            max_output_tokens=payload.max_output_tokens,
            requested_model=payload.model,
        )

        request_id = f"req_{uuid4().hex[:12]}"
        req_log = RequestLog(
            id=request_id,
            is_demo=is_demo,
            provider_id=candidate.model.provider_id,
            provider_name=candidate.model.provider.provider_type,
            model_id=candidate.model.id,
            model_name=candidate.model.model_name,
            model_tier=candidate.model.tier,
            is_local=candidate.model.is_local,
            routing_policy=policy,
            routing_reason=candidate.reason,
            max_output_tokens=payload.max_output_tokens,
            prompt_stored=store_content,
            prompt_text=payload.prompt if store_content else None,
            created_at=utc_now(),
        )

        # Step 2: Atomic budget reservation (never runs fallback for local_only/cloud_only)
        allow_fallback = (
            policy not in ("local_only", "cloud_only")
            and not routing_settings.local_only_global
            and routing_settings.fallback_to_local
        )
        decision = self.budget_engine.try_reserve_atomic(
            db,
            request_log=req_log,
            model=candidate.model,
            prompt=payload.prompt,
            system_prompt=payload.system_prompt,
            max_output_tokens=payload.max_output_tokens,
            is_demo=is_demo,
            global_strict_mode=routing_settings.strict_budget_mode,
            allow_fallback_signal=allow_fallback,
        )

        fallback_used = candidate.is_fallback
        selected_model: ModelConfig = candidate.model
        routing_reason = candidate.reason
        reservation_ids = decision.reservation_ids

        # Step 3: Budget-aware fallback to local model if allowed
        if not decision.allowed:
            if decision.fallback_recommended and allow_fallback:
                fallback = self.router.pick_local_fallback(
                    db,
                    is_demo=is_demo,
                    routing_settings=routing_settings,
                    exclude_model_id=candidate.model.id,
                )
                if fallback is None:
                    req_log.status = "rejected_budget"
                    req_log.error_code = "budget_exceeded"
                    req_log.error_message = (
                        decision.reason + " No local fallback model available."
                    )[:500]
                    db.add(req_log)
                    db.commit()
                    raise_budget_exceeded(decision)

                selected_model = fallback.model
                routing_reason = f"{fallback.reason} (Original block: {decision.reason})"[:320]
                fallback_used = True
                req_log.provider_id = selected_model.provider_id
                req_log.provider_name = selected_model.provider.provider_type
                req_log.model_id = selected_model.id
                req_log.model_name = selected_model.model_name
                req_log.model_tier = selected_model.tier
                req_log.is_local = True
                req_log.routing_reason = routing_reason
                req_log.estimated_cost_nano_usd = 0
                db.add(req_log)
                db.commit()
                reservation_ids = []
            else:
                raise_budget_exceeded(decision)

        # Step 4: Execute against concrete provider adapter
        adapter = self.adapter_override or get_provider_adapter(
            selected_model.provider.provider_type,
            base_url=selected_model.provider.base_url,
            timeout_seconds=selected_model.provider.timeout_seconds,
        )
        gen_req = GenerationRequest(
            prompt=payload.prompt,
            model_name=selected_model.model_name,
            max_output_tokens=payload.max_output_tokens,
            system_prompt=payload.system_prompt,
            temperature=payload.temperature,
            timeout_seconds=selected_model.provider.timeout_seconds,
            base_url=selected_model.provider.base_url,
        )

        try:
            result = await adapter.generate(gen_req)
        except ProviderError as exc:
            if exc.uncertain:
                hold_reservations_uncertain(db, reservation_ids=reservation_ids)
                req_log.status = "uncertain"
                req_log.cost_status = "uncertain"
                req_log.actual_cost_nano_usd = decision.estimated_cost_nano_usd
            else:
                release_reservations(db, reservation_ids=reservation_ids)
                req_log.status = "failed"
                req_log.cost_status = "local_no_api_cost" if selected_model.is_local else "exact"
                req_log.actual_cost_nano_usd = 0
            req_log.error_code = exc.error_code
            req_log.error_message = exc.message[:500]
            db.add(req_log)
            db.commit()
            logger.warning(
                "provider_generation_error",
                extra={
                    "extra_fields": {
                        "request_id": req_log.id,
                        "provider": req_log.provider_name,
                        "model": req_log.model_name,
                        "uncertain": exc.uncertain,
                        "error_code": exc.error_code,
                    }
                },
            )
            raise
        except Exception as exc:
            # Unexpected exception after dispatch -> conservative hold on hosted requests
            hold_reservations_uncertain(db, reservation_ids=reservation_ids)
            req_log.status = "uncertain"
            req_log.cost_status = "uncertain"
            req_log.error_code = "unexpected_provider_error"
            req_log.error_message = f"Unexpected error: {type(exc).__name__}"
            db.add(req_log)
            db.commit()
            raise RoutingError(
                "Unexpected error while invoking provider; reservation held conservatively.",
                error_code="unexpected_provider_error",
                status_code=502,
            ) from exc

        # Step 5: Compute exact cost and reconcile reservation
        if selected_model.is_local:
            actual_cost_nano = 0
            cost_status = "local_no_api_cost"
        elif result.usage_reported and selected_model.pricing_known:
            actual_cost_nano = calculate_token_cost_nano(
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                input_cost_per_1m_nano_usd=selected_model.input_cost_per_1m_nano_usd,
                output_cost_per_1m_nano_usd=selected_model.output_cost_per_1m_nano_usd,
            )
            cost_status = "exact"
            settle_reservations(
                db, reservation_ids=reservation_ids, actual_cost_nano_usd=actual_cost_nano
            )
        else:
            # Provider did not report exact usage; keep conservative reservation held.
            actual_cost_nano = decision.estimated_cost_nano_usd
            cost_status = "estimated"
            hold_reservations_uncertain(db, reservation_ids=reservation_ids)

        req_log.input_tokens = result.input_tokens
        req_log.output_tokens = result.output_tokens
        req_log.actual_cost_nano_usd = actual_cost_nano
        req_log.cost_status = cost_status
        req_log.latency_ms = result.latency_ms
        req_log.status = "fallback_completed" if fallback_used else "completed"
        if store_content:
            req_log.response_text = result.text
        db.add(req_log)
        db.commit()

        logger.info(
            "gateway_request_completed",
            extra={
                "extra_fields": {
                    "request_id": req_log.id,
                    "demo": is_demo,
                    "provider": req_log.provider_name,
                    "model": req_log.model_name,
                    "is_local": req_log.is_local,
                    "input_tokens": req_log.input_tokens,
                    "output_tokens": req_log.output_tokens,
                    "hosted_cost_usd": nano_to_usd_str(actual_cost_nano),
                    "status": req_log.status,
                }
            },
        )

        est_nano = req_log.estimated_cost_nano_usd
        return GenerateResponse(
            request_id=req_log.id,
            text=result.text,
            provider=req_log.provider_name,
            model=req_log.model_name,
            model_tier=req_log.model_tier,
            is_local=req_log.is_local,
            routing_policy=req_log.routing_policy,
            routing_reason=req_log.routing_reason,
            usage=TokenUsageSchema(
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                total_tokens=result.input_tokens + result.output_tokens,
            ),
            estimated_cost_usd=nano_to_usd_str(est_nano),
            hosted_cost_usd=nano_to_usd_str(actual_cost_nano),
            estimated_cost_inr=nano_to_inr_str(est_nano, usd_to_inr),
            hosted_cost_inr=nano_to_inr_str(actual_cost_nano, usd_to_inr),
            cost_status=cost_status,
            latency_ms=result.latency_ms,
            status=req_log.status,
            demo=is_demo,
            currency_note=(
                f"INR converted at estimated rate ₹{usd_to_inr}/USD "
                f"(updated {app_settings.exchange_rate_updated_at.date().isoformat()})."
            ),
            fallback_used=fallback_used,
            created_at=req_log.created_at,
        )
