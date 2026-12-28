"""Month arithmetic. A month is text, YYYY-MM."""

import re

_MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")


def parse_month(text: str) -> str:
    """Return the month unchanged, or raise ValueError if it is not a valid YYYY-MM."""
    if not _MONTH.fullmatch(text):
        raise ValueError(f"not a month in the form YYYY-MM: {text!r}")
    return text


def shift_month(month: str, offset: int) -> str:
    """Move a month by a number of calendar months, for example 2026-01 by -1 is 2025-12."""
    year, number = parse_month(month).split("-")
    total = int(year) * 12 + int(number) - 1 + offset
    return f"{total // 12:04d}-{total % 12 + 1:02d}"
