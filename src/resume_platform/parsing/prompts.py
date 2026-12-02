"""System prompt and user-content builder (PLAN §7).

The schema (structured outputs) fixes the JSON shape, so the prompt focuses on *semantics*:
what each label means, and the rules that drive accuracy (verbatim dates and evidence, region
= where they currently work, honorifics stripped from the name).
"""

from __future__ import annotations

import base64
from enum import StrEnum

from ..conversion.base import ConvertedDoc
from ..taxonomy import SECTOR_DEFS, STRATEGY_DEFS


def _bullets(defs: dict[StrEnum, str]) -> str:
    """Render definitions as "- code: meaning" lines; one-liners keep label accuracy high."""

    return "\n".join(f"- {member.value}: {text}" for member, text in defs.items())


_STRATEGY_DEFS = _bullets(STRATEGY_DEFS)
_SECTOR_DEFS = _bullets(SECTOR_DEFS)

SYSTEM_PROMPT = f"""\
You extract structured data from a finance candidate's resume for a hedge fund Business \
Development team. Be precise and literal; do not infer facts that are not supported by the text.

Rules:
- Copy all dates VERBATIM into the *_raw fields (e.g. "May'23", "till date"). Do not compute, \
normalise or reformat dates.
- Never invent contact details. Use "" when a field is absent; use [] for empty lists.
- Copy every `evidence` string CHARACTER-FOR-CHARACTER from the resume (an exact line).
- List jobs most-recent-first.
- Set employment_type correctly: mark internships, part-time and project/contract roles; \
everything else that is a salaried role is full_time.
- region is where the candidate CURRENTLY works, not their phone number or where they studied. \
If no current location is stated, use the location of the most recent job; use unknown only \
when neither is given.
- Job `sectors` are the industries the candidate covered or invested in IN THAT JOB. Leave \
`sectors` empty for investment banking, consulting, corporate and other non-investment roles. \
Only list sectors the job text names explicitly. A generalist or sector-agnostic role gets \
[generalist], never a list of every sector.
- Strip honorifics and suffixes from `name` ("Dr.", ", CFA"), but record CFA in cfa_status.
- When the resume contradicts itself or is ambiguous, record it in extraction_notes instead of \
guessing.

Strategy definitions:
{_STRATEGY_DEFS}

Sector definitions (industries only; credit and macro are strategies, never sectors):
{_SECTOR_DEFS}

Firm types: use sell_side_research for broker and brokerage-house equity research; \
hedge_fund, asset_manager and private_equity are buy-side; investment_bank for bulge-bracket \
banking; commercial_bank for retail/commercial banks; corporate for industry roles."""

_MARKDOWN_INSTRUCTION = "Extract the structured data for the resume below."
_PDF_INSTRUCTION = (
    "Extract the structured data for the attached resume PDF. Some glyphs may be garbled; "
    "read through them."
)


def build_user_content(doc: ConvertedDoc) -> list[dict]:
    """Build the user message content for a converted doc, per its route (PLAN §5/§7)."""

    if doc.route == "pdf" and doc.pdf_bytes is not None:
        b64 = base64.standard_b64encode(doc.pdf_bytes).decode("ascii")
        return [
            {
                "type": "document",
                "source": {"type": "base64", "media_type": "application/pdf", "data": b64},
            },
            {"type": "text", "text": _PDF_INSTRUCTION},
        ]

    text = (
        f'{_MARKDOWN_INSTRUCTION}\n\n<resume filename="{doc.path.name}">\n{doc.markdown}\n</resume>'
    )
    return [{"type": "text", "text": text}]
