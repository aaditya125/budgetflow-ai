"""Timezone-aware UTC and budget-period utilities."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def validate_timezone(tz_name: str) -> ZoneInfo:
    """Validate and return an IANA ZoneInfo instance."""
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown IANA timezone: {tz_name!r}") from exc


def ensure_utc(dt: datetime) -> datetime:
    """Attach UTC if naive (SQLite returns naive datetimes), else convert to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def get_period_key(period: str, tz_name: str, now_utc: datetime | None = None) -> str:
    """Compute canonical period identifier in the budget's explicit timezone."""
    tz = validate_timezone(tz_name)
    local_dt = ensure_utc(now_utc or utc_now()).astimezone(tz)
    if period == "daily":
        return local_dt.strftime("%Y-%m-%d")
    if period == "monthly":
        return local_dt.strftime("%Y-%m")
    raise ValueError(f"Unsupported budget period: {period!r}")


def get_period_bounds_utc(
    period: str, tz_name: str, now_utc: datetime | None = None
) -> tuple[datetime, datetime]:
    """Return [start_utc, end_utc) for the current budget period in `tz_name`."""
    tz = validate_timezone(tz_name)
    local_dt = ensure_utc(now_utc or utc_now()).astimezone(tz)
    if period == "daily":
        start_local = datetime.combine(local_dt.date(), time.min, tzinfo=tz)
        end_local = start_local + timedelta(days=1)
    elif period == "monthly":
        start_local = datetime(local_dt.year, local_dt.month, 1, tzinfo=tz)
        if local_dt.month == 12:
            end_local = datetime(local_dt.year + 1, 1, 1, tzinfo=tz)
        else:
            end_local = datetime(local_dt.year, local_dt.month + 1, 1, tzinfo=tz)
    else:
        raise ValueError(f"Unsupported budget period: {period!r}")
    return start_local.astimezone(UTC), end_local.astimezone(UTC)
