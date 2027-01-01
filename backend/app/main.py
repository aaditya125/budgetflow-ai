"""BudgetFlow AI FastAPI application entrypoint."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1.routes import router as v1_router
from app.core.config import get_settings
from app.core.exceptions import BudgetFlowError
from app.core.logging import configure_logging
from app.database.session import Base, get_engine, get_session_factory, init_engine
from app.models import entities  # noqa: F401
from app.schemas.api import HealthResponse
from app.services.seed import ensure_core_defaults, seed_demo_data

logger = logging.getLogger(__name__)


def init_database(*, seed_demo: bool = True) -> None:
    """Create tables if missing (Alembic used in prod/Docker), bootstrap defaults, seed demo."""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    session = get_session_factory()()
    try:
        ensure_core_defaults(session)
        if seed_demo:
            seed_demo_data(session)
    finally:
        session.close()


def create_app(
    *,
    database_url: str | None = None,
    auto_seed_demo: bool | None = None,
) -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    if database_url is not None:
        init_engine(database_url)
    should_seed = settings.auto_seed_demo if auto_seed_demo is None else auto_seed_demo

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        init_database(seed_demo=should_seed)
        logger.info(
            "budgetflow_started",
            extra={
                "extra_fields": {
                    "host": settings.host,
                    "port": settings.port,
                    "demo_mode_default": settings.demo_mode_default,
                    "auth_enabled": bool(settings.budgetflow_api_key),
                }
            },
        )
        yield

    app = FastAPI(
        title="BudgetFlow AI Gateway API",
        version=settings.app_version,
        description=(
            "Local-first AI cost management gateway. Tracks token usage, enforces daily/monthly "
            "budgets with atomic reservations, and routes requests between Ollama and hosted "
            "AI providers. **Warning**: do not expose an unauthenticated instance publicly."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(BudgetFlowError)
    async def handle_budgetflow_error(_request: Request, exc: BudgetFlowError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error_code": "validation_error",
                "message": "Invalid request payload or query parameters.",
                "details": {"errors": exc.errors()},
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled_exception", extra={"extra_fields": {"type": type(exc).__name__}}
        )
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "internal_error",
                "message": "An unexpected internal error occurred.",
                "details": {},
            },
        )

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    def health() -> HealthResponse:
        db_status = "ok"
        try:
            with get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            db_status = "error"
        return HealthResponse(
            status="ok" if db_status == "ok" else "degraded",
            app=settings.app_name,
            version=settings.app_version,
            environment=settings.environment,
            demo_mode_default=settings.demo_mode_default,
            database=db_status,
        )

    app.include_router(v1_router)
    return app


app = create_app()
