"""API integration tests covering health, validation, demo isolation, and CRUD flows."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert data["app"] == "BudgetFlow AI"


def test_usage_summary_reads_seeded_demo_data(client: TestClient) -> None:
    resp = client.get("/api/v1/usage/summary?mode=demo")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_demo"] is True
    assert data["total_requests"] >= 1
    assert data["budget_utilization_pct"] > 0
    assert data["exchange_rate_is_estimate"] is True


def test_generate_validation_error(client: TestClient) -> None:
    resp = client.post("/api/v1/generate", json={"prompt": "", "max_output_tokens": 0})
    assert resp.status_code == 422
    assert resp.json()["error_code"] == "validation_error"


def test_demo_reset_does_not_touch_real_budgets_or_data(client: TestClient) -> None:
    # Create a custom real-mode budget
    create_resp = client.post(
        "/api/v1/budgets",
        json={
            "name": "Real Production Guard",
            "period": "monthly",
            "limit_usd": "25.00",
            "warning_threshold_pct": 85,
            "timezone": "UTC",
            "exceeded_action": "reject",
            "strict_mode": True,
            "enabled": True,
            "is_demo": False,
        },
    )
    assert create_resp.status_code == 201
    real_budget_id = create_resp.json()["id"]

    # Reset demo data
    reset_resp = client.post("/api/v1/demo/reset")
    assert reset_resp.status_code == 200

    # Real budget MUST still exist; demo budgets should be cleared
    real_list = client.get("/api/v1/budgets?mode=real").json()
    assert any(b["id"] == real_budget_id for b in real_list)

    demo_list = client.get("/api/v1/budgets?mode=demo").json()
    assert len(demo_list) == 0

    # Re-seed demo data cleanly
    seed_resp = client.post("/api/v1/demo/seed?reset_first=true")
    assert seed_resp.status_code == 200
    assert seed_resp.json()["demo_requests"] >= 90


def test_providers_never_expose_api_keys(client: TestClient) -> None:
    resp = client.get("/api/v1/providers")
    assert resp.status_code == 200
    body_text = resp.text.lower()
    assert "sk-" not in body_text
    assert "openai_api_key" in body_text  # only the env var name source indicator


def test_settings_update_currency_and_exchange_rate(client: TestClient) -> None:
    resp = client.put(
        "/api/v1/settings",
        json={"display_currency": "USD", "usd_to_inr_rate": "85.25"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["display_currency"] == "USD"
    assert data["usd_to_inr_rate"] == "85.25"
    assert data["exchange_rate_is_estimate"] is True


def test_request_history_filters_and_pagination(client: TestClient) -> None:
    resp = client.get("/api/v1/requests?mode=demo&page=1&page_size=10")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 10
    assert data["total"] >= 90
    first_id = data["items"][0]["id"]

    detail = client.get(f"/api/v1/requests/{first_id}")
    assert detail.status_code == 200
    assert detail.json()["prompt_text"] is None
    assert detail.json()["response_text"] is None
