"""SQLAlchemy 2.0 ORM models for BudgetFlow AI.

All monetary values are stored as signed 64-bit integer nano-USD (1 USD = 1e9 nano-USD).
All timestamps are stored as UTC datetimes.
API keys and credentials are NEVER stored in database tables.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time_utils import utc_now
from app.database.session import Base


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class Provider(Base):
    __tablename__ = "providers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(32), nullable=False)  # mock, ollama, openai
    base_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_local: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    timeout_seconds: Mapped[float] = mapped_column(Float, default=60.0, nullable=False)
    connection_status: Mapped[str] = mapped_column(
        String(32), default="unknown", nullable=False
    )  # connected, disconnected, unconfigured, unknown
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    models: Mapped[list[ModelConfig]] = relationship(
        "ModelConfig", back_populates="provider", cascade="all, delete-orphan"
    )


class ModelConfig(Base):
    __tablename__ = "models"
    __table_args__ = (
        UniqueConstraint("provider_id", "model_name", name="uq_provider_model_name"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=lambda: _new_id("mdl"))
    provider_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("providers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    tier: Mapped[str] = mapped_column(
        String(32), default="budget_cloud", nullable=False
    )  # local, budget_cloud, premium_cloud
    is_local: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    pricing_known: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    input_cost_per_1m_nano_usd: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    output_cost_per_1m_nano_usd: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    context_window: Mapped[int] = mapped_column(Integer, default=16384, nullable=False)
    max_output_tokens: Mapped[int] = mapped_column(Integer, default=4096, nullable=False)
    is_demo_model: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    provider: Mapped[Provider] = relationship("Provider", back_populates="models")


class Budget(Base):
    __tablename__ = "budgets"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _new_id("bgt"))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    period: Mapped[str] = mapped_column(String(16), nullable=False)  # daily, monthly
    limit_nano_usd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    warning_threshold_pct: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    exceeded_action: Mapped[str] = mapped_column(
        String(32), default="fallback_local", nullable=False
    )  # reject, fallback_local
    strict_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    reservations: Mapped[list[BudgetReservation]] = relationship(
        "BudgetReservation", back_populates="budget", cascade="all, delete-orphan"
    )


class RequestLog(Base):
    __tablename__ = "requests"
    __table_args__ = (
        Index("ix_requests_demo_created", "is_demo", "created_at"),
        Index("ix_requests_provider_status", "provider_name", "status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _new_id("req"))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    provider_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)
    model_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    model_tier: Mapped[str] = mapped_column(String(32), default="local", nullable=False)
    is_local: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    routing_policy: Mapped[str] = mapped_column(String(48), nullable=False)
    routing_reason: Mapped[str] = mapped_column(String(320), nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_output_tokens: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    estimated_cost_nano_usd: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    actual_cost_nano_usd: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    cost_status: Mapped[str] = mapped_column(
        String(32), default="local_no_api_cost", nullable=False
    )  # exact, estimated, uncertain, local_no_api_cost
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="completed", nullable=False
    )  # completed, fallback_completed, rejected_budget, rejected_strict, failed, uncertain
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    prompt_stored: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    prompt_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    reservations: Mapped[list[BudgetReservation]] = relationship(
        "BudgetReservation", back_populates="request", cascade="all, delete-orphan"
    )


class BudgetReservation(Base):
    __tablename__ = "budget_reservations"
    __table_args__ = (
        Index("ix_res_budget_period_state", "budget_id", "period_key", "state"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _new_id("res"))
    request_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    budget_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("budgets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    period_key: Mapped[str] = mapped_column(String(16), nullable=False)  # YYYY-MM-DD or YYYY-MM
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    reserved_nano_usd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    settled_nano_usd: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    state: Mapped[str] = mapped_column(
        String(24), default="reserved", nullable=False
    )  # reserved, settled, released, uncertain_held
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    budget: Mapped[Budget] = relationship("Budget", back_populates="reservations")
    request: Mapped[RequestLog] = relationship("RequestLog", back_populates="reservations")


class RoutingSettings(Base):
    __tablename__ = "routing_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    default_policy: Mapped[str] = mapped_column(
        String(48), default="local_first", nullable=False
    )  # local_first, local_only, cloud_only, budget_aware_fallback, lowest_cost
    local_only_global: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fallback_to_local: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    strict_budget_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    preferred_local_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    preferred_cloud_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class AppSettings(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    display_currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    usd_to_inr_rate: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), default=Decimal("84.5000"), nullable=False
    )
    exchange_rate_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    exchange_rate_source: Mapped[str] = mapped_column(
        String(64), default="manual_estimate", nullable=False
    )
    demo_mode: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    store_prompt_content: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    retention_days: Mapped[int] = mapped_column(Integer, default=90, nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    theme: Mapped[str] = mapped_column(String(16), default="dark", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
