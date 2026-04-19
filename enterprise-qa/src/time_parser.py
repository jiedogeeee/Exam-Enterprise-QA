from __future__ import annotations

import calendar
import re
from datetime import date

from .models import ParsedTimeRange


def _month_range(year: int, month: int) -> tuple[date, date]:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def parse_time_range(question: str, current_date: date) -> ParsedTimeRange:
    result = ParsedTimeRange()
    normalized = question.replace(" ", "")

    if "最近" in normalized:
        result.is_recent = True

    if "全员大会" in normalized:
        result.referenced_event = "2026-03-01-allhands.md"

    if "技术同步会" in normalized:
        result.referenced_event = "2026-03-15-tech-sync.md"

    if "上个月" in normalized:
        year = current_date.year
        month = current_date.month - 1
        if month == 0:
            year -= 1
            month = 12
        result.start_date, result.end_date = _month_range(year, month)
        result.year = year
        result.month = month
        return result

    quarter_match = re.search(r"(?:(\d{4})年)?Q([1-4])", normalized, re.IGNORECASE)
    if quarter_match:
        year = int(quarter_match.group(1) or current_date.year)
        quarter = int(quarter_match.group(2))
        month = (quarter - 1) * 3 + 1
        start_date = date(year, month, 1)
        end_year = year
        end_month = month + 2
        _, end_date = _month_range(end_year, end_month)
        result.year = year
        result.quarter = quarter
        result.start_date = start_date
        result.end_date = end_date
        return result

    month_match = re.search(r"(?:(\d{4})年)?(\d{1,2})月", normalized)
    if month_match:
        year = int(month_match.group(1) or current_date.year)
        month = int(month_match.group(2))
        if 1 <= month <= 12:
            result.start_date, result.end_date = _month_range(year, month)
            result.year = year
            result.month = month
            return result

    year_match = re.search(r"(\d{4})年", normalized)
    if year_match:
        year = int(year_match.group(1))
        result.year = year
        result.start_date = date(year, 1, 1)
        result.end_date = date(year, 12, 31)
        return result

    return result
