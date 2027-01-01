"""Structured JSON logging with secret and prompt redaction."""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

REDACTED_KEYS = {
    "authorization",
    "api_key",
    "openai_api_key",
    "budgetflow_api_key",
    "prompt",
    "response",
    "response_text",
    "prompt_text",
    "messages",
    "secret",
    "password",
    "token",
}

KEY_PATTERN = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|Bearer\s+[A-Za-z0-9._\-]{12,})")


def _redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return KEY_PATTERN.sub("[REDACTED]", value)
    if isinstance(value, dict):
        return {
            k: "[REDACTED]" if k.lower() in REDACTED_KEYS else _redact_value(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    return value


class JsonRedactingFormatter(logging.Formatter):
    """Formats log records as single-line JSON with sensitive fields scrubbed."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact_value(record.getMessage()),
        }
        extra = getattr(record, "extra_fields", None)
        if isinstance(extra, dict):
            payload.update(_redact_value(extra))
        if record.exc_info:
            payload["exception"] = _redact_value(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonRedactingFormatter())
    root.handlers = [handler]
