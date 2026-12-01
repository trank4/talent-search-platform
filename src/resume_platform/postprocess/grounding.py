"""Evidence-quote verification against our own converted Markdown (PLAN §9).

Each ``evidence`` string the model returns must appear in the normalized Markdown we produced
(never in anything the LLM generated). We compare after lowercasing, collapsing whitespace and
stripping Markdown table pipes, with a fuzzy threshold to absorb minor punctuation differences.

Why the ligature map matters here: before normalization, the correct quote
"Quantitative Developer" scores ~85.7 against a raw PDF line "Quan�ta�ve Developer" (a false
alarm); after normalization it scores 100.
"""

from __future__ import annotations

import re

from rapidfuzz import fuzz

from ..config import settings

_PIPES = re.compile(r"[|#>*`_]")
_WS = re.compile(r"\s+")


def _norm(text: str) -> str:
    text = _PIPES.sub(" ", text.lower())
    return _WS.sub(" ", text).strip()


def grounding_score(evidence: str, source_markdown: str) -> float:
    """Fuzzy partial-ratio of the evidence quote against the source (0-100)."""

    e = _norm(evidence)
    if not e:
        return 0.0
    return fuzz.partial_ratio(e, _norm(source_markdown))


def is_grounded(evidence: str, source_markdown: str, min_ratio: int | None = None) -> bool:
    threshold = settings.grounding_min_ratio if min_ratio is None else min_ratio
    return grounding_score(evidence, source_markdown) >= threshold
