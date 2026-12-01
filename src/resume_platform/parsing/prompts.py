"""System prompt and user-content builder (PLAN §7).

The schema (structured outputs) fixes the JSON shape, so the prompt focuses on *semantics*:
what each label means, and the rules that drive accuracy (verbatim dates and evidence, region
= where they currently work, honorifics stripped from the name).
"""

from __future__ import annotations

import base64

from ..conversion.base import ConvertedDoc

# One-line definitions keep label accuracy high. Keep in sync with taxonomy.py.
_STRATEGY_DEFS = """\
- fundamental_equity: company-level research and modelling, long/short equity
- systematic_quant: builds or backtests signals or models
- quant_dev: engineering in pricing or trading libraries (C++/C#)
- credit: corporate/sovereign credit, high yield, distressed
- macro: rates, FX, cross-asset macro
- private_markets: private equity, venture, private credit
- other: none of the above"""

_SECTOR_DEFS = """\
- technology: software, semis, hardware, internet
- media_telecom: media, telecom, entertainment (TMT = technology + media_telecom)
- healthcare: pharma, biotech, medtech, diagnostics, hospitals
- financials: banks, insurers, asset managers, exchanges
- energy: oil & gas, renewables, utilities-adjacent power
- industrials: capital goods, transport, aerospace & defence
- consumer: retail, staples, discretionary, leisure
- real_estate: REITs, property
- materials: chemicals, metals & mining, packaging
- utilities: regulated power, water, gas utilities
- generalist: no stated sector focus"""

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
- region is where the candidate CURRENTLY works, not their phone number or where they studied.
- Strip honorifics and suffixes from `name` ("Dr.", ", CFA"), but record CFA in cfa_status.
- When the resume contradicts itself or is ambiguous, record it in extraction_notes instead of \
guessing.

Strategy definitions:
{_STRATEGY_DEFS}

Sector definitions (industries only; credit and macro are strategies, never sectors):
{_SECTOR_DEFS}

Firm types: use sell_side_research for broker research houses (e.g. ICICI Securities, Kotak); \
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
