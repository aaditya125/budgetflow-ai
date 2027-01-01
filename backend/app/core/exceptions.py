"""Consistent application exception hierarchy for BudgetFlow AI."""

from __future__ import annotations

from typing import Any


class BudgetFlowError(Exception):
    """Base application error mapped cleanly to JSON API responses."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(
        self,
        message: str,
        *,
        error_code: str | None = None,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if status_code is not None:
            self.status_code = status_code
        self.details = details or {}


class NotFoundError(BudgetFlowError):
    status_code = 404
    error_code = "not_found"


class ValidationError(BudgetFlowError):
    status_code = 422
    error_code = "validation_error"


class ConflictError(BudgetFlowError):
    status_code = 409
    error_code = "conflict"


class BudgetExceededError(BudgetFlowError):
    status_code = 429
    error_code = "budget_exceeded"


class StrictBudgetError(BudgetFlowError):
    status_code = 422
    error_code = "strict_budget_unbounded"


class RoutingError(BudgetFlowError):
    status_code = 503
    error_code = "routing_failed"


class ProviderError(BudgetFlowError):
    status_code = 502
    error_code = "provider_error"

    def __init__(
        self,
        message: str,
        *,
        uncertain: bool = False,
        error_code: str | None = None,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code or ("provider_uncertain" if uncertain else "provider_error"),
            status_code=status_code or (504 if uncertain else 502),
            details=details,
        )
        self.uncertain = uncertain


class AuthenticationError(BudgetFlowError):
    status_code = 401
    error_code = "unauthorized"
