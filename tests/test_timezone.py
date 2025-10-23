import pytest
from datetime import datetime
from zoneinfo import ZoneInfo
from board_gc_brief.utils.timezone import (
    get_chicago_time,
    format_date,
    format_iso_timestamp,
    parse_iso_timestamp,
)


def test_get_chicago_time():
    now = get_chicago_time()
    assert now.tzinfo == ZoneInfo("America/Chicago")


def test_format_date():
    dt = datetime(2025, 10, 22, 15, 30, tzinfo=ZoneInfo("America/Chicago"))
    assert format_date(dt) == "2025-10-22"


def test_format_iso_timestamp():
    dt = datetime(2025, 10, 22, 15, 30, 45, tzinfo=ZoneInfo("America/Chicago"))
    iso = format_iso_timestamp(dt)
    assert iso.startswith("2025-10-22T15:30:45")
    assert "-05:00" in iso or "-06:00" in iso  # CST or CDT


def test_parse_iso_timestamp():
    iso = "2025-10-22T15:30:45-05:00"
    dt = parse_iso_timestamp(iso)
    assert dt.year == 2025
    assert dt.month == 10
    assert dt.day == 22
