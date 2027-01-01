"""Tests for budget enforcement, strict mode, reservations, failures, and concurrency."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.budgets.reservations import compute_budget_utilization
from app.core.exceptions import BudgetExceededError, ProviderError, StrictBudgetError
from app.core.money import usd_to_nano
from app.database.session import get_session_factory
from app.models.entities import Budget, BudgetReservation, ModelConfig, RequestLog
from app.providers.mock import MockProviderAdapter
from app.schemas.api import GenerateRequest
from app.services.gateway import GatewayService


def _set_single_demo_budget(
    db, *, limit_usd: str, exceeded_action: str = "reject", strict_mode: bool = True
) -> Budget:
    # Delete any existing demo budgets
    for b in db.scalars(select(Budget).where(Budget.is_demo.is_(True))).all():
        db.delete(b)
    db.commit()

    budget = Budget(
        name="Tiny Test Budget",
        period="monthly",
        limit_nano_usd=usd_to_nano(Decimal(limit_usd)),
        warning_threshold_pct=80,
        timezone="UTC",
        exceeded_action=exceeded_action,
        strict_mode=strict_mode,
        enabled=True,
        is_demo=True,
    )
    db.add(budget)
    db.commit()
    db.refresh(budget)
    return budget


@pytest.mark.asyncio
async def test_reservation_settled_on_success(db_session) -> None:
    budget = _set_single_demo_budget(db_session, limit_usd="1.00")
    service = GatewayService()

    resp = await service.generate(
        db_session,
        GenerateRequest(
            prompt="Explain database normalization.",
            routing="cloud_only",
            model="mock-cloud-premium",
            max_output_tokens=200,
            demo=True,
        ),
    )
    assert resp.demo is True
    assert resp.provider == "mock"
    assert Decimal(resp.hosted_cost_usd) > Decimal("0")
    assert Decimal(resp.hosted_cost_usd) <= Decimal(resp.estimated_cost_usd)

    util = compute_budget_utilization(db_session, budget)
    assert util.reserved_nano_usd == 0
    assert util.uncertain_held_nano_usd == 0
    assert util.settled_nano_usd > 0

    req = db_session.get(RequestLog, resp.request_id)
    assert req is not None
    assert req.prompt_stored is False
    assert req.prompt_text is None
    assert req.response_text is None


@pytest.mark.asyncio
async def test_budget_exceeded_rejects_when_configured(db_session) -> None:
    _set_single_demo_budget(db_session, limit_usd="0.0005", exceeded_action="reject")
    service = GatewayService()

    with pytest.raises(BudgetExceededError):
        await service.generate(
            db_session,
            GenerateRequest(
                prompt="Write a long explanation of distributed systems.",
                routing="cloud_only",
                model="mock-cloud-premium",
                max_output_tokens=500,
                demo=True,
            ),
        )

    rejected = db_session.scalars(
        select(RequestLog).where(RequestLog.status == "rejected_budget")
    ).all()
    assert len(rejected) == 1


@pytest.mark.asyncio
async def test_budget_aware_fallback_routes_to_local(db_session) -> None:
    _set_single_demo_budget(db_session, limit_usd="0.0005", exceeded_action="fallback_local")
    service = GatewayService()

    resp = await service.generate(
        db_session,
        GenerateRequest(
            prompt="Explain binary search.",
            routing="budget_aware_fallback",
            max_output_tokens=1000,
            demo=True,
        ),
    )
    assert resp.is_local is True
    assert resp.fallback_used is True
    assert resp.model == "mock-local-fast"
    assert resp.hosted_cost_usd == "0.000000"
    assert "fallback" in resp.routing_reason.lower()


@pytest.mark.asyncio
async def test_strict_mode_rejects_unknown_pricing_model(db_session) -> None:
    _set_single_demo_budget(db_session, limit_usd="5.00", strict_mode=True)
    model = db_session.get(ModelConfig, "mdl_mock_premium")
    assert model is not None
    model.pricing_known = False
    db_session.commit()

    service = GatewayService()
    with pytest.raises(StrictBudgetError):
        await service.generate(
            db_session,
            GenerateRequest(
                prompt="Test strict pricing check.",
                routing="cloud_only",
                model="mock-cloud-premium",
                max_output_tokens=200,
                demo=True,
            ),
        )


@pytest.mark.asyncio
async def test_confirmed_failure_releases_reservation(db_session) -> None:
    budget = _set_single_demo_budget(db_session, limit_usd="1.00")
    service = GatewayService(adapter_override=MockProviderAdapter(fail_mode="confirmed"))

    with pytest.raises(ProviderError) as exc_info:
        await service.generate(
            db_session,
            GenerateRequest(
                prompt="Trigger confirmed failure.",
                routing="cloud_only",
                model="mock-cloud-premium",
                max_output_tokens=200,
                demo=True,
            ),
        )
    assert exc_info.value.uncertain is False

    util = compute_budget_utilization(db_session, budget)
    assert util.committed_nano_usd == 0
    res = db_session.scalars(select(BudgetReservation)).first()
    assert res is not None and res.state == "released"


@pytest.mark.asyncio
async def test_uncertain_failure_holds_reservation_conservatively(db_session) -> None:
    budget = _set_single_demo_budget(db_session, limit_usd="1.00")
    service = GatewayService(adapter_override=MockProviderAdapter(fail_mode="uncertain"))

    with pytest.raises(ProviderError) as exc_info:
        await service.generate(
            db_session,
            GenerateRequest(
                prompt="Trigger timeout after dispatch.",
                routing="cloud_only",
                model="mock-cloud-premium",
                max_output_tokens=200,
                demo=True,
            ),
        )
    assert exc_info.value.uncertain is True

    util = compute_budget_utilization(db_session, budget)
    assert util.uncertain_held_nano_usd > 0
    assert util.committed_nano_usd == util.uncertain_held_nano_usd


def test_concurrent_requests_cannot_overspend_budget(temp_db_url: str, db_session) -> None:
    # Budget fits ONLY 1 reservation of mock-cloud-premium (max_output_tokens=1000 ≈ $0.0101).
    # A slow adapter holds the first request in-flight so the other 5 threads collide while
    # reservation #1 is actively held in state='reserved'.
    import threading
    import time

    from app.providers.base import (
        ConnectionTestResult,
        GenerationRequest,
        GenerationResult,
        ProviderAdapter,
    )

    class SlowMockAdapter(ProviderAdapter):
        provider_type = "mock"

        def is_configured(self) -> bool:
            return True

        async def test_connection(self, *, base_url=None, timeout_seconds=10.0):
            return ConnectionTestResult(True, "connected", "ok")

        async def generate(self, request: GenerationRequest) -> GenerationResult:
            time.sleep(0.18)
            return GenerationResult(
                text="slow ok",
                input_tokens=10,
                output_tokens=40,
                latency_ms=180,
                usage_reported=True,
            )

    budget = _set_single_demo_budget(db_session, limit_usd="0.012", exceeded_action="reject")
    session_factory = get_session_factory()
    start_gate = threading.Barrier(6)

    def worker(idx: int) -> str:
        sess = session_factory()
        try:
            service = GatewayService(adapter_override=SlowMockAdapter())
            start_gate.wait(timeout=5)
            asyncio.run(
                service.generate(
                    sess,
                    GenerateRequest(
                        prompt=f"Concurrent request #{idx}",
                        routing="cloud_only",
                        model="mock-cloud-premium",
                        max_output_tokens=1000,
                        demo=True,
                    ),
                )
            )
            return "ok"
        except BudgetExceededError:
            return "rejected"
        finally:
            sess.close()

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(worker, range(6)))

    assert outcomes.count("ok") == 1
    assert outcomes.count("rejected") == 5

    verify_sess = session_factory()
    try:
        util = compute_budget_utilization(verify_sess, verify_sess.get(Budget, budget.id))
        assert util.committed_nano_usd <= budget.limit_nano_usd
        assert util.reserved_nano_usd == 0
    finally:
        verify_sess.close()
