"""Minimal normalization applied to all converted text (PLAN §5).

Convert, don't clean: we only collapse whitespace and repair a fixed set of broken
ligatures. No content rewriting, section detection or date reformatting -- that is
Claude's job, and further cleaning is future work.
"""

from __future__ import annotations

import re

# Some PDF fonts drop the "ti" ligature, leaving the Unicode replacement char
# (e.g. "Quan�ta�ve" for "Quantitative"). "�" -> "ti" is a heuristic, which is
# why such PDFs are still routed to Claude as the original (see quality.py). Map by
# glyph only; never special-case a file name.
LIGATURE_FIXES: dict[str, str] = {
    "�": "ti",
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬀ": "ff",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
}

_SPACES = re.compile(r"[ \t\f\v]+")
_TRAILING = re.compile(r" *\n")
_BLANKS = re.compile(r"\n{3,}")


def fix_ligatures(text: str) -> str:
    for broken, fixed in LIGATURE_FIXES.items():
        text = text.replace(broken, fixed)
    return text


def normalize(text: str) -> str:
    """Repair ligatures and collapse whitespace, preserving line/paragraph structure."""

    text = fix_ligatures(text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _SPACES.sub(" ", text)
    text = _TRAILING.sub("\n", text)
    text = _BLANKS.sub("\n\n", text)
    return text.strip()
