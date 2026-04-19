from __future__ import annotations

from datetime import date

from src.time_parser import parse_time_range


def test_parse_specific_month():
    parsed = parse_time_range("张三 2 月迟到几次？", date(2026, 3, 27))
    assert parsed.year == 2026
    assert parsed.month == 2
    assert parsed.start_date.isoformat() == "2026-02-01"
    assert parsed.end_date.isoformat() == "2026-02-28"


def test_parse_last_month():
    parsed = parse_time_range("张三上个月迟到几次？", date(2026, 3, 27))
    assert parsed.month == 2
    assert parsed.start_date.isoformat() == "2026-02-01"
