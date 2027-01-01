"""Budget enforcement engine with strict mode and atomic reservation checks."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.budgets.reservations import (
    BudgetUtilization,
    compute_budget_utilization,
    create_reservations_for_request,
)
from app.core.exceptions import BudgetExceededError, StrictBudgetError
from app.core.money import estimate_max_request_cost_nano, nano_to_usd_str
from app.database.session import begin_immediate
from app.models.entities import Budget, ModelConfig, RequestLog


@dataclass(slots=True)
class ReservationDecision:
    allowed: bool
    reservation_ids: list[str] = field(default_factory=list)
    estimated_input_tokens: int = 0
    estimated_cost_nano_usd: int = 0
    blocking_budget: Budget | None = None
    reason: str = ""
    fallback_recommended: bool = False


class BudgetEngine:
    """Evaluates active daily/monthly budgets and reserves max estimated cost atomically."""

    def list_active_budgets(self, db: Session, *, is_demo: bool) -> list[Budget]:
        return list(
            db.scalars(
                select(Budget)
                .where(Budget.enabled.is_(True), Budget.is_demo == is_demo)
                .order_by(Budget.period.asc(), Budget.created_at.asc())
            ).all()
        )

    def get_utilizations(self, db: Session, *, is_demo: bool) -> list[BudgetUtilization]:
        budgets = self.list_active_budgets(db, is_demo=is_demo)
        return [compute_budget_utilization(db, b) for b in budgets]

    def estimate_for_model(
        self,
        *,
        model: ModelConfig,
        prompt: str,
        system_prompt: str | None,
        max_output_tokens: int,
        strict_mode: bool,
    ) -> tuple[int, int]:
        """Return (estimated_input_tokens, max_cost_nano_usd)."""
        if model.is_local:
            return estimate_max_request_cost_nano(
                prompt=prompt,
                system_prompt=system_prompt,
                max_output_tokens=max_output_tokens,
                input_cost_per_1m_nano_usd=0,
                output_cost_per_1m_nano_usd=0,
            )

        if max_output_tokens is None or max_output_tokens <= 0:
            raise StrictBudgetError(
                "Strict budget mode requires a positive max_output_tokens bound for hosted models."
            )

        if strict_mode and not model.pricing_known:
            raise StrictBudgetError(
                f"Model '{model.model_name}' does not have verified pricing configured. "
                "Strict budget mode rejects unbounded hosted requests.",
                details={"model": model.model_name},
            )

        if model.pricing_known and (
            model.input_cost_per_1m_nano_usd < 0 or model.output_cost_per_1m_nano_usd < 0
        ):
            raise StrictBudgetError("Model pricing cannot be negative.")

        if strict_mode and max_output_tokens > model.max_output_tokens:
            raise StrictBudgetError(
                f"Requested max_output_tokens ({max_output_tokens}) exceeds configured model "
                f"bound ({model.max_output_tokens}).",
                details={
                    "requested": max_output_tokens,
                    "model_max_output_tokens": model.max_output_tokens,
                },
            )

        return estimate_max_request_cost_nano(
            prompt=prompt,
            system_prompt=system_prompt,
            max_output_tokens=max_output_tokens,
            input_cost_per_1m_nano_usd=model.input_cost_per_1m_nano_usd,
            output_cost_per_1m_nano_usd=model.output_cost_per_1m_nano_usd,
        )

    def try_reserve_atomic(
        self,
        db: Session,
        *,
        request_log: RequestLog,
        model: ModelConfig,
        prompt: str,
        system_prompt: str | None,
        max_output_tokens: int,
        is_demo: bool,
        global_strict_mode: bool,
        allow_fallback_signal: bool = True,
    ) -> ReservationDecision:
        """Atomically persist request shell and reserve max cost across all active budgets.

        Uses SQLite BEGIN IMMEDIATE so concurrent requests serialize cleanly.
        """
        if model.is_local:
            est_in, _ = self.estimate_for_model(
                model=model,
                prompt=prompt,
                system_prompt=system_prompt,
                max_output_tokens=max_output_tokens,
                strict_mode=False,
            )
            request_log.estimated_cost_nano_usd = 0
            with begin_immediate(db):
                db.add(request_log)
            return ReservationDecision(
                allowed=True,
                reservation_ids=[],
                estimated_input_tokens=est_in,
                estimated_cost_nano_usd=0,
                reason="Local model execution requires no hosted API budget reservation.",
            )

        with begin_immediate(db):
            budgets = self.list_active_budgets(db, is_demo=is_demo)
            effective_strict = global_strict_mode or any(b.strict_mode for b in budgets)

            est_in, max_cost_nano = self.estimate_for_model(
                model=model,
                prompt=prompt,
                system_prompt=system_prompt,
                max_output_tokens=max_output_tokens,
                strict_mode=effective_strict,
            )

            blocking: Budget | None = None
            blocking_util: BudgetUtilization | None = None
            for budget in budgets:
                util = compute_budget_utilization(db, budget)
                if util.committed_nano_usd + max_cost_nano > budget.limit_nano_usd:
                    blocking = budget
                    blocking_util = util
                    break

            if blocking is not None and blocking_util is not None:
                msg = (
                    f"{blocking.period.title()} budget '{blocking.name}' exceeded: "
                    f"estimated max ${nano_to_usd_str(max_cost_nano)} exceeds remaining "
                    f"${nano_to_usd_str(blocking_util.remaining_nano_usd)} "
                    f"(limit ${nano_to_usd_str(blocking.limit_nano_usd)})."
                )
                fallback_allowed = (
                    allow_fallback_signal and blocking.exceeded_action == "fallback_local"
                )
                if not fallback_allowed:
                    request_log.status = "rejected_budget"
                    request_log.error_code = "budget_exceeded"
                    request_log.error_message = msg[:500]
                    request_log.estimated_cost_nano_usd = max_cost_nano
                    db.add(request_log)
                    # commit happens on exiting context manager
                return ReservationDecision(
                    allowed=False,
                    estimated_input_tokens=est_in,
                    estimated_cost_nano_usd=max_cost_nano,
                    blocking_budget=blocking,
                    reason=msg,
                    fallback_recommended=fallback_allowed,
                )

            request_log.estimated_cost_nano_usd = max_cost_nano
            db.add(request_log)
            db.flush()

            reservations = create_reservations_for_request(
                db,
                request_id=request_log.id,
                budgets=budgets,
                amount_nano_usd=max_cost_nano,
                is_demo=is_demo,
            )
            db.flush()
            res_ids = [r.id for r in reservations]

        return ReservationDecision(
            allowed=True,
            reservation_ids=res_ids,
            estimated_input_tokens=est_in,
            estimated_cost_nano_usd=max_cost_nano,
            reason=(
                f"Reserved max ${nano_to_usd_str(max_cost_nano)} across "
                f"{len(res_ids)} active budget(s)."
            ),
        )


def raise_budget_exceeded(decision: ReservationDecision) -> None:
    raise BudgetExceededError(
        decision.reason,
        details={
            "estimated_cost_usd": nano_to_usd_str(decision.estimated_cost_nano_usd),
            "budget_name": decision.blocking_budget.name if decision.blocking_budget else None,
            "budget_period": decision.blocking_budget.period if decision.blocking_budget else None,
        },
    )
