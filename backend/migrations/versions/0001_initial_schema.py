"""Initial BudgetFlow AI schema.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-26
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "providers",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("provider_type", sa.String(length=32), nullable=False),
        sa.Column("base_url", sa.String(length=255), nullable=True),
        sa.Column("is_local", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("timeout_seconds", sa.Float(), nullable=False),
        sa.Column("connection_status", sa.String(length=32), nullable=False),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "models",
        sa.Column("id", sa.String(length=80), nullable=False),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("tier", sa.String(length=32), nullable=False),
        sa.Column("is_local", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("pricing_known", sa.Boolean(), nullable=False),
        sa.Column("input_cost_per_1m_nano_usd", sa.BigInteger(), nullable=False),
        sa.Column("output_cost_per_1m_nano_usd", sa.BigInteger(), nullable=False),
        sa.Column("context_window", sa.Integer(), nullable=False),
        sa.Column("max_output_tokens", sa.Integer(), nullable=False),
        sa.Column("is_demo_model", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["provider_id"], ["providers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_id", "model_name", name="uq_provider_model_name"),
    )
    op.create_index("ix_models_provider_id", "models", ["provider_id"], unique=False)

    op.create_table(
        "budgets",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("period", sa.String(length=16), nullable=False),
        sa.Column("limit_nano_usd", sa.BigInteger(), nullable=False),
        sa.Column("warning_threshold_pct", sa.Integer(), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("exceeded_action", sa.String(length=32), nullable=False),
        sa.Column("strict_mode", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_budgets_is_demo", "budgets", ["is_demo"], unique=False)

    op.create_table(
        "requests",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("provider_id", sa.String(length=64), nullable=True),
        sa.Column("provider_name", sa.String(length=64), nullable=False),
        sa.Column("model_id", sa.String(length=80), nullable=True),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("model_tier", sa.String(length=32), nullable=False),
        sa.Column("is_local", sa.Boolean(), nullable=False),
        sa.Column("routing_policy", sa.String(length=48), nullable=False),
        sa.Column("routing_reason", sa.String(length=320), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("max_output_tokens", sa.Integer(), nullable=False),
        sa.Column("estimated_cost_nano_usd", sa.BigInteger(), nullable=False),
        sa.Column("actual_cost_nano_usd", sa.BigInteger(), nullable=False),
        sa.Column("cost_status", sa.String(length=32), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.String(length=500), nullable=True),
        sa.Column("prompt_stored", sa.Boolean(), nullable=False),
        sa.Column("prompt_text", sa.Text(), nullable=True),
        sa.Column("response_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_requests_created_at", "requests", ["created_at"], unique=False)
    op.create_index("ix_requests_is_demo", "requests", ["is_demo"], unique=False)
    op.create_index("ix_requests_demo_created", "requests", ["is_demo", "created_at"], unique=False)
    op.create_index(
        "ix_requests_provider_status", "requests", ["provider_name", "status"], unique=False
    )

    op.create_table(
        "budget_reservations",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("budget_id", sa.String(length=64), nullable=False),
        sa.Column("period_key", sa.String(length=16), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("reserved_nano_usd", sa.BigInteger(), nullable=False),
        sa.Column("settled_nano_usd", sa.BigInteger(), nullable=False),
        sa.Column("state", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["budget_id"], ["budgets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["request_id"], ["requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_budget_reservations_budget_id", "budget_reservations", ["budget_id"], unique=False
    )
    op.create_index(
        "ix_budget_reservations_is_demo", "budget_reservations", ["is_demo"], unique=False
    )
    op.create_index(
        "ix_budget_reservations_request_id", "budget_reservations", ["request_id"], unique=False
    )
    op.create_index(
        "ix_res_budget_period_state",
        "budget_reservations",
        ["budget_id", "period_key", "state"],
        unique=False,
    )

    op.create_table(
        "routing_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("default_policy", sa.String(length=48), nullable=False),
        sa.Column("local_only_global", sa.Boolean(), nullable=False),
        sa.Column("fallback_to_local", sa.Boolean(), nullable=False),
        sa.Column("strict_budget_mode", sa.Boolean(), nullable=False),
        sa.Column("preferred_local_model", sa.String(length=120), nullable=True),
        sa.Column("preferred_cloud_model", sa.String(length=120), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "app_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("display_currency", sa.String(length=8), nullable=False),
        sa.Column("usd_to_inr_rate", sa.Numeric(precision=12, scale=4), nullable=False),
        sa.Column("exchange_rate_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exchange_rate_source", sa.String(length=64), nullable=False),
        sa.Column("demo_mode", sa.Boolean(), nullable=False),
        sa.Column("store_prompt_content", sa.Boolean(), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("theme", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("app_settings")
    op.drop_table("routing_settings")
    op.drop_index("ix_res_budget_period_state", table_name="budget_reservations")
    op.drop_index("ix_budget_reservations_request_id", table_name="budget_reservations")
    op.drop_index("ix_budget_reservations_is_demo", table_name="budget_reservations")
    op.drop_index("ix_budget_reservations_budget_id", table_name="budget_reservations")
    op.drop_table("budget_reservations")
    op.drop_index("ix_requests_provider_status", table_name="requests")
    op.drop_index("ix_requests_demo_created", table_name="requests")
    op.drop_index("ix_requests_is_demo", table_name="requests")
    op.drop_index("ix_requests_created_at", table_name="requests")
    op.drop_table("requests")
    op.drop_index("ix_budgets_is_demo", table_name="budgets")
    op.drop_table("budgets")
    op.drop_index("ix_models_provider_id", table_name="models")
    op.drop_table("models")
    op.drop_table("providers")
