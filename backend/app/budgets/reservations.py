"""Atomic budget reservations, settlement, release, and conservative holds."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.time_utils import get_period_key, utc_now
from app.models.entities import Budget, BudgetReservation


@dataclass(slots=True)
class BudgetUtilization:
    budget: Budget
    period_key: str
    settled_nano_usd: int
    reserved_nano_usd: int
    uncertain_held_nano_usd: int

    @property
    def committed_nano_usd(self) -> int:
        return self.settled_nano_usd + self.reserved_nano_usd + self.uncertain_held_nano_usd

    @property
    def remaining_nano_usd(self) -> int:
        return max(0, self.budget.limit_nano_usd - self.committed_nano_usd)

    @property
    def utilization_pct(self) -> float:
        if self.budget.limit_nano_usd <= 0:
            return 100.0
        return round((self.committed_nano_usd / self.budget.limit_nano_usd) * 100.0, 2)

    @property
    def status(self) -> str:
        if self.committed_nano_usd >= self.budget.limit_nano_usd:
            return "exceeded"
        if self.utilization_pct >= self.budget.warning_threshold_pct:
            return "warning"
        return "healthy"


def compute_budget_utilization(
    db: Session,
    budget: Budget,
    *,
    period_key: str | None = None,
) -> BudgetUtilization:
    """Compute exact settled, in-flight reserved, and uncertain-held totals."""
    key = period_key or get_period_key(budget.period, budget.timezone)
    rows = db.execute(
        select(
            BudgetReservation.state,
            func.coalesce(func.sum(BudgetReservation.reserved_nano_usd), 0),
            func.coalesce(func.sum(BudgetReservation.settled_nano_usd), 0),
        )
        .where(
            BudgetReservation.budget_id == budget.id,
            BudgetReservation.period_key == key,
            BudgetReservation.is_demo == budget.is_demo,
        )
        .group_by(BudgetReservation.state)
    ).all()

    settled = 0
    reserved = 0
    uncertain = 0
    for state, sum_reserved, sum_settled in rows:
        if state == "settled":
            settled += int(sum_settled)
        elif state == "reserved":
            reserved += int(sum_reserved)
        elif state == "uncertain_held":
            uncertain += int(sum_reserved)
        # 'released' rows contribute 0

    return BudgetUtilization(
        budget=budget,
        period_key=key,
        settled_nano_usd=settled,
        reserved_nano_usd=reserved,
        uncertain_held_nano_usd=uncertain,
    )


def create_reservations_for_request(
    db: Session,
    *,
    request_id: str,
    budgets: list[Budget],
    amount_nano_usd: int,
    is_demo: bool,
) -> list[BudgetReservation]:
    """Create reservation rows (caller MUST hold atomic BEGIN IMMEDIATE transaction)."""
    now = utc_now()
    created: list[BudgetReservation] = []
    for budget in budgets:
        key = get_period_key(budget.period, budget.timezone, now)
        res = BudgetReservation(
            request_id=request_id,
            budget_id=budget.id,
            period_key=key,
            is_demo=is_demo,
            reserved_nano_usd=amount_nano_usd,
            settled_nano_usd=0,
            state="reserved",
            created_at=now,
            updated_at=now,
        )
        db.add(res)
        created.append(res)
    return created


def settle_reservations(
    db: Session,
    *,
    reservation_ids: list[str],
    actual_cost_nano_usd: int,
) -> None:
    """Reconcile active reservations with reported actual usage cost."""
    if not reservation_ids:
        return
    now = utc_now()
    rows = db.scalars(
        select(BudgetReservation).where(BudgetReservation.id.in_(reservation_ids))
    ).all()
    for row in rows:
        row.state = "settled"
        row.settled_nano_usd = actual_cost_nano_usd
        row.updated_at = now
    db.commit()


def release_reservations(db: Session, *, reservation_ids: list[str]) -> None:
    """Release active reservations after a confirmed non-billable failure."""
    if not reservation_ids:
        return
    now = utc_now()
    rows = db.scalars(
        select(BudgetReservation).where(BudgetReservation.id.in_(reservation_ids))
    ).all()
    for row in rows:
        row.state = "released"
        row.settled_nano_usd = 0
        row.updated_at = now
    db.commit()


def hold_reservations_uncertain(db: Session, *, reservation_ids: list[str]) -> None:
    """Conservatively hold reservations when provider outcome/billing is uncertain."""
    if not reservation_ids:
        return
    now = utc_now()
    rows = db.scalars(
        select(BudgetReservation).where(BudgetReservation.id.in_(reservation_ids))
    ).all()
    for row in rows:
        row.state = "uncertain_held"
        row.updated_at = now
    db.commit()
