"""Tests for routing policies, local-only guarantees, and missing credentials."""

from __future__ import annotations

import pytest

from app.core.exceptions import RoutingError
from app.models.entities import ModelConfig, RoutingSettings
from app.providers.openai import OpenAIProviderAdapter
from app.schemas.api import GenerateRequest
from app.services.gateway import GatewayService


@pytest.mark.asyncio
async def test_local_only_never_routes_to_cloud_model(db_session) -> None:
    service = GatewayService()
    with pytest.raises(RoutingError) as exc_info:
        await service.generate(
            db_session,
            GenerateRequest(
                prompt="Sensitive local prompt",
                routing="local_only",
                model="mock-cloud-premium",
                max_output_tokens=150,
                demo=True,
            ),
        )
    assert exc_info.value.error_code == "local_only_violation"


@pytest.mark.asyncio
async def test_global_local_only_flag_blocks_cloud_request(db_session) -> None:
    routing = db_session.get(RoutingSettings, 1)
    assert routing is not None
    routing.local_only_global = True
    db_session.commit()

    service = GatewayService()
    # Unpinned cloud_only request is safely forced to local execution.
    resp = await service.generate(
        db_session,
        GenerateRequest(
            prompt="Attempted cloud override",
            routing="cloud_only",
            max_output_tokens=150,
            demo=True,
        ),
    )
    assert resp.is_local is True
    assert resp.hosted_cost_usd == "0.000000"
    assert "global local-only" in resp.routing_reason.lower()

    # Explicitly pinned cloud model is strictly rejected.
    with pytest.raises(RoutingError) as exc_info:
        await service.generate(
            db_session,
            GenerateRequest(
                prompt="Explicit cloud override",
                routing="cloud_only",
                model="mock-cloud-premium",
                max_output_tokens=150,
                demo=True,
            ),
        )
    assert exc_info.value.error_code == "local_only_violation"


@pytest.mark.asyncio
async def test_local_only_fails_safely_when_no_local_model_enabled(db_session) -> None:
    local_mdl = db_session.get(ModelConfig, "mdl_mock_local")
    assert local_mdl is not None
    local_mdl.enabled = False
    db_session.commit()

    service = GatewayService()
    with pytest.raises(RoutingError) as exc_info:
        await service.generate(
            db_session,
            GenerateRequest(
                prompt="Keep this local!",
                routing="local_only",
                max_output_tokens=150,
                demo=True,
            ),
        )
    assert exc_info.value.error_code == "no_local_model_available"


@pytest.mark.asyncio
async def test_openai_unconfigured_without_api_key() -> None:
    adapter = OpenAIProviderAdapter(api_key="")
    assert adapter.is_configured() is False
    result = await adapter.test_connection()
    assert result.connected is False
    assert result.status == "unconfigured"
    assert "OPENAI_API_KEY" in result.message
