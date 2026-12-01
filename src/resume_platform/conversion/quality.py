"""Lossy-conversion check and routing decision (PLAN §5).

Runs on the *pre-normalization* text so it can see broken glyphs before the ligature map
hides them. A lossy PDF is re-sent to Claude as the original file (route "pdf"); a lossy
DOCX stays Markdown with a flag (we do not shell out to LibreOffice).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

Route = Literal["markdown", "pdf"]

REPLACEMENT_CHAR = "�"
MIN_CHARS = 1500
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


@dataclass
class QualityReport:
    char_count: int
    has_replacement_char: bool
    has_email: bool
    route: Route
    reasons: list[str] = field(default_factory=list)


def assess(raw_text: str, suffix: str) -> QualityReport:
    """Decide the route from pre-normalization text and record why."""

    reasons: list[str] = []

    has_replacement = REPLACEMENT_CHAR in raw_text
    if has_replacement:
        reasons.append("contains replacement char (lossy glyphs)")

    char_count = len(raw_text)
    if char_count < MIN_CHARS:
        reasons.append(f"short text ({char_count} < {MIN_CHARS} chars)")

    has_email = bool(_EMAIL.search(raw_text))
    if not has_email:
        reasons.append("no email-like token")

    lossy = has_replacement or char_count < MIN_CHARS or not has_email
    # Only a PDF can be re-sent as the original to Claude; a lossy DOCX stays markdown.
    route: Route = "pdf" if (lossy and suffix.lower() == ".pdf") else "markdown"

    return QualityReport(
        char_count=char_count,
        has_replacement_char=has_replacement,
        has_email=has_email,
        route=route,
        reasons=reasons,
    )
