"""Turn repository records into the one DataFrame the filters, charts and table share.

Pure functions (no Streamlit), so they are unit-tested; ``streamlit_app.py`` caches the result.
"""

from __future__ import annotations

import pandas as pd

from resume_platform.storage.repository import CandidateRepository
from resume_platform.taxonomy import (
    CFA_STATUS_LABELS,
    REGION_LABELS,
    SECTOR_LABELS,
    SENIORITY_BAND_LABELS,
    STRATEGY_LABELS,
)

# Code -> label lookups keyed by plain strings (the DataFrame holds codes as str).
REGION = {k.value: v for k, v in REGION_LABELS.items()}
STRATEGY = {k.value: v for k, v in STRATEGY_LABELS.items()}
SECTOR = {k.value: v for k, v in SECTOR_LABELS.items()}
CFA = {k.value: v for k, v in CFA_STATUS_LABELS.items()}
SENIORITY = {k.value: v for k, v in SENIORITY_BAND_LABELS.items()}

# Coarser CFA grouping for the sidebar filter; the full status stays everywhere else.
CFA_GROUP = {"chartered": "Chartered", "partial": "Partial", "no": "No"}
CFA_GROUP_OF = {
    "charterholder": "chartered",
    "level3_passed": "partial",
    "level2_passed": "partial",
    "level1_passed": "partial",
    "candidate": "partial",
    "none": "no",
}


def label(code: str | None, labels: dict[str, str]) -> str:
    return labels.get(code, code or "—") if code else "—"


def labels(codes: list[str] | None, lookup: dict[str, str]) -> str:
    return ", ".join(label(c, lookup) for c in (codes or []))


def search_text(record: dict) -> str:
    """Lower-cased text the keyword filter searches: name, firms, titles, skills, summary."""

    f, x = record["features"], record.get("extract") or {}
    parts = [f.get("name"), f.get("summary"), f.get("current_firm"), f.get("current_title")]
    parts += [j.get("firm") for j in record.get("jobs_normalized", [])]
    parts += [j.get("title") for j in record.get("jobs_normalized", [])]
    parts += x.get("technical_skills", []) + x.get("other_certifications", [])
    parts += [e.get("institution") for e in x.get("education", [])]
    return " ".join(p for p in parts if p).lower()


def candidates_frame(repo: CandidateRepository) -> pd.DataFrame:
    """Candidates DataFrame plus the ``search_text`` column; list columns stay lists."""

    df = repo.candidates()
    df["search_text"] = [search_text(r) for r in repo.records]
    for col in ("strategies", "primary_sectors"):
        df[col] = df[col].map(lambda v: v if isinstance(v, list) else [])
    df["cfa_group"] = df["cfa_status"].map(CFA_GROUP_OF).fillna("no")
    df["needs_review"] = df["needs_review"].fillna(False).astype(bool)
    return df


def results_table(df: pd.DataFrame) -> pd.DataFrame:
    """Display columns for the results table, in reviewer-facing labels."""

    return pd.DataFrame(
        {
            "⚠": df["needs_review"].map(lambda v: "⚠" if v else ""),
            "Name": df["name"],
            "Current firm": df["current_firm"],
            "Current title": df["current_title"],
            "Region": df["region"].map(lambda c: label(c, REGION)),
            "Strategy": df["strategies"].map(lambda c: labels(c, STRATEGY)),
            "Sectors": df["primary_sectors"].map(lambda c: labels(c, SECTOR)),
            "Years (FT)": df["total_years_ft"],
            "CFA": df["cfa_status"].map(lambda c: label(c, CFA)),
        }
    ).reset_index(drop=True)
