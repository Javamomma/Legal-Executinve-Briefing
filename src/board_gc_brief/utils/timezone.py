from datetime import datetime
from zoneinfo import ZoneInfo

CHICAGO_TZ = ZoneInfo("America/Chicago")


def get_chicago_time() -> datetime:
    """Get current time in America/Chicago timezone."""
    return datetime.now(CHICAGO_TZ)


def format_date(dt: datetime) -> str:
    """Format datetime as YYYY-MM-DD."""
    return dt.strftime("%Y-%m-%d")


def format_iso_timestamp(dt: datetime) -> str:
    """Format datetime as ISO8601 string."""
    return dt.isoformat()


def parse_iso_timestamp(iso_string: str) -> datetime:
    """Parse ISO8601 string to datetime."""
    return datetime.fromisoformat(iso_string)
