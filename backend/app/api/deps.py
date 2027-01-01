"""FastAPI dependencies (optional API key auth when configured)."""

from __future__ import annotations

import secrets

from fastapi import Header

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError


def verify_optional_api_key(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    """Enforce bearer/API-key authentication only when BUDGETFLOW_API_KEY is set."""
    expected = get_settings().budgetflow_api_key
    if not expected:
        return

    provided = x_api_key
    if not provided and authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()

    if not provided or not secrets.compare_digest(provided, expected):
        raise AuthenticationError(
            "Missing or invalid gateway API key.",
            details={"hint": "Supply Authorization: Bearer <token> or X-API-Key header."},
        )
