"""Date and financial year utilities"""
from datetime import datetime, date
from typing import Tuple


def get_current_financial_year() -> Tuple[date, date]:
    """Get current financial year (April to March)"""
    today = date.today()
    if today.month >= 4:
        # Financial year started this year
        start_date = date(today.year, 4, 1)
        end_date = date(today.year + 1, 3, 31)
    else:
        # Financial year started last year
        start_date = date(today.year - 1, 4, 1)
        end_date = date(today.year, 3, 31)
    return start_date, end_date


def get_financial_year_string(start_date: date) -> str:
    """Get financial year string (e.g., '2024-2025')"""
    end_year = start_date.year + 1
    return f"{start_date.year}-{end_year}"


def is_date_in_financial_year(check_date: date, fy_start: date, fy_end: date) -> bool:
    """Check if date is within financial year"""
    return fy_start <= check_date <= fy_end


def parse_date_range(start_date_str: str, end_date_str: str) -> Tuple[datetime, datetime]:
    """Parse date range strings to datetime objects"""
    start = datetime.fromisoformat(start_date_str.replace("Z", "+00:00"))
    end = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
    return start, end
