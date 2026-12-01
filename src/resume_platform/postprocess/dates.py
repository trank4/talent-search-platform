"""Verbatim date strings -> (year, month) | PRESENT | None (PLAN §9).

The LLM copies dates exactly; this module interprets them. It is deliberately forgiving of
the messy real-world formats in the resumes (apostrophe years, typos, separators) and is the
most heavily unit-tested module in the project.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# 3-letter stems cover full names, abbreviations and the "Mayr" typo (-> "may").
_MONTH3: dict[str, int] = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

_PRESENT_TOKENS = ("till date", "till now", "to date", "present", "current", "ongoing", "now")
_LEADING = re.compile(r"^(since|from|w\.?e\.?f\.?|starting)\s+", re.IGNORECASE)
_RANGE_SPLIT = re.compile(r"\s*(?:–|—|~|\bto\b|\buntil\b|\bthrough\b)\s*", re.IGNORECASE)
_YEAR4 = re.compile(r"(?:19|20)\d{2}")
_YEAR2 = re.compile(r"'(\d{2})")
_WORD = re.compile(r"[a-zA-Z]{3,9}")


@dataclass(frozen=True)
class ParsedDate:
    year: int | None
    month: int | None  # None when only a year is given
    is_present: bool
    note: str  # "", "year only", "unparseable"

    @property
    def ok(self) -> bool:
        return self.is_present or self.year is not None


def _month_num(token: str) -> int | None:
    token = token.lower()
    if token.startswith("sept"):
        return 9
    return _MONTH3.get(token[:3])


def parse_date(raw: str) -> ParsedDate:
    """Parse a single verbatim date token."""

    s = (raw or "").strip()
    if not s:
        return ParsedDate(None, None, False, "unparseable")

    low = s.lower()
    if any(tok in low for tok in _PRESENT_TOKENS):
        return ParsedDate(None, None, True, "")

    low = _LEADING.sub("", low)

    month = None
    word = _WORD.search(low)
    if word:
        month = _month_num(word.group())

    year: int | None = None
    y4 = _YEAR4.search(low)
    if y4:
        year = int(y4.group())
    else:
        y2 = _YEAR2.search(low)
        if y2:
            year = 2000 + int(y2.group(1))

    if year is None:
        return ParsedDate(None, month, False, "unparseable")
    note = "" if month is not None else "year only"
    return ParsedDate(year, month, False, note)


def split_range(raw: str) -> tuple[str, str]:
    """Split "May 2021 to Present" into ("May 2021", "Present"). No delimiter -> (raw, "")."""

    s = (raw or "").strip()
    parts = _RANGE_SPLIT.split(s, maxsplit=1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return s, ""


_DURATION = re.compile(
    r"(?:(\d+)\s*(?:years?|yrs?))?\s*(?:(\d+)\s*(?:months?|mos?))?",
    re.IGNORECASE,
)


def parse_duration_months(raw: str) -> int | None:
    """Parse "8 years 10 months" -> 106 months. Returns None if nothing matches."""

    s = (raw or "").strip()
    if not s:
        return None
    m = _DURATION.search(s)
    if not m or (m.group(1) is None and m.group(2) is None):
        return None
    years = int(m.group(1) or 0)
    months = int(m.group(2) or 0)
    return years * 12 + months
