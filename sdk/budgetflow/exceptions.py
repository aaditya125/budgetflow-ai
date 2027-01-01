"""Exception classes raised by the BudgetFlow AI Python SDK."""

from __future__ import annotations

from typing import Any


class BudgetFlowError(Exception):
    """Base exception for all BudgetFlow SDK errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str = "sdk_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}


class AuthenticationError(BudgetFlowError):
    """Raised when the gateway rejects the API key (HTTP 401)."""


class BudgetExceededError(BudgetFlowError):
    """Raised when a request would exceed an active daily or monthly budget (HTTP 429)."""


class StrictBudgetError(BudgetFlowError):
    """Raised when strict budget mode rejects an unbounded request (HTTP 422)."""


class ValidationError(BudgetFlowError):
    """Raised on invalid request parameters (HTTP 400/422)."""


class RoutingError(BudgetFlowError):
    """Raised when no eligible model satisfies the routing policy."""


class ProviderError(BudgetFlowError):
    """Raised when the underlying AI provider fails or times out."""
