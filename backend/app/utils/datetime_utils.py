"""UTC timestamp formatting helpers."""

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format ending with 'Z'."""
    return utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")


def format_clock_time(seconds_offset: int = 0) -> str:
    """Return HH:MM:SS clock stamp for deterministic simulation logs."""
    base_hour = 19
    total_seconds = base_hour * 3600 + max(0, int(seconds_offset))
    hours = (total_seconds // 3600) % 24
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
