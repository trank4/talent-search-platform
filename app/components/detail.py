"""Candidate detail panel (PLAN §12): header, KPI chips, jobs + timeline, education, evidence.

``jobs_table`` and ``timeline_figure`` are pure and unit-tested; ``render`` draws the panel.
"""

from __future__ import annotations

from datetime import date
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import theme
from app.data import CFA, REGION, SECTOR, SENIORITY, STRATEGY, label, labels
from resume_platform.config import settings
from resume_platform.taxonomy import (
    DEGREE_LEVEL_LABELS,
    EMPLOYMENT_TYPE_LABELS,
    FIRM_TYPE_LABELS,
)

EMPLOYMENT = {k.value: v for k, v in EMPLOYMENT_TYPE_LABELS.items()}
FIRM_TYPE = {k.value: v for k, v in FIRM_TYPE_LABELS.items()}
DEGREE = {k.value: v for k, v in DEGREE_LEVEL_LABELS.items()}


def _to_date(value: str | None, as_of: date, end: bool = False) -> date | None:
    """'YYYY-MM' / 'YYYY' / 'present' -> a date; year-only ends at December."""

    if not value:
        return None
    if value == "present":
        return as_of
    year, _, month = value.partition("-")
    return date(int(year), int(month or (12 if end else 1)), 1)


def jobs_table(jobs: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Firm": [j["firm"] for j in jobs],
            "Title": [j["title"] for j in jobs],
            "Type": [label(j["employment_type"], EMPLOYMENT) for j in jobs],
            "Firm type": [label(j["firm_type"], FIRM_TYPE) for j in jobs],
            "Start": [j["start"] or "—" for j in jobs],
            "End": [j["end"] or "—" for j in jobs],
            "Years": [j["years"] for j in jobs],
            "Sectors": [labels(j["sectors"], SECTOR) for j in jobs],
        }
    )


def timeline_figure(jobs: list[dict], as_of: date | None = None) -> go.Figure:
    """Horizontal bars per dated job; duration-only jobs are left out (no anchor in time)."""

    as_of = as_of or settings.as_of_date
    fig = go.Figure()
    for j in reversed(jobs):  # oldest at the bottom
        start, end = _to_date(j["start"], as_of), _to_date(j["end"], as_of, end=True)
        if start is None or end is None:
            continue
        full_time = j["employment_type"] == "full_time"
        fig.add_bar(
            y=[f"{j['firm']}"],
            base=[start.isoformat()],
            x=[(end - start).days * 86_400_000],  # ms, for a date axis
            orientation="h",
            marker_color=theme.BLUE if full_time else theme.GREY_2,
            hovertemplate=f"{escape(j['title'])}<br>{j['start']} – {j['end']}<extra></extra>",
            showlegend=False,
        )
    fig.update_xaxes(type="date")
    fig.update_layout(height=60 + 28 * max(len(fig.data), 1), barmode="overlay", bargap=0.35)
    return fig


def _chip(text: str) -> str:
    return f'<span class="mlp-chip">{escape(text)}</span>'


def render(record: dict) -> None:
    f, x = record["features"], record.get("extract") or {}
    role = " · ".join(p for p in (f.get("current_title"), f.get("current_firm")) if p)
    st.markdown(
        f'<div class="mlp-header"><h3>{escape(f.get("name") or "Unknown")}</h3>'
        f"<p>{escape(role or 'No current role')}</p></div>",
        unsafe_allow_html=True,
    )
    chips = [
        f"{f.get('total_years_ft', 0)} yrs full-time",
        f"{f.get('buy_side_years', 0)} yrs buy-side",
        label(f.get("seniority_band"), SENIORITY),
        label(f.get("cfa_status"), CFA),
        label(f.get("region"), REGION),
    ]
    st.markdown(" ".join(_chip(c) for c in chips), unsafe_allow_html=True)
    if f.get("summary"):
        st.write(f["summary"])

    jobs = record.get("jobs_normalized", [])
    st.markdown('<p class="mlp-label">Experience</p>', unsafe_allow_html=True)
    if jobs:
        st.dataframe(jobs_table(jobs), hide_index=True, width="stretch")
        st.plotly_chart(timeline_figure(jobs), width="stretch", config=theme.PLOTLY_CONFIG)
    else:
        st.caption("No jobs extracted.")

    left, right = st.columns(2)
    with left:
        st.markdown('<p class="mlp-label">Education</p>', unsafe_allow_html=True)
        for e in x.get("education", []):
            degree = e.get("degree") or label(e.get("degree_level"), DEGREE)
            st.markdown(f"**{e.get('institution', '')}** — {degree} {e.get('end_raw', '')}")
    with right:
        st.markdown('<p class="mlp-label">Skills & languages</p>', unsafe_allow_html=True)
        for name, key in (
            ("Skills", "technical_skills"),
            ("Languages", "languages"),
            ("Certifications", "other_certifications"),
        ):
            st.markdown(f"**{name}:** {escape(', '.join(x.get(key, [])) or '—')}")

    st.markdown('<p class="mlp-label">Labels and evidence</p>', unsafe_allow_html=True)
    for name, value, ev in (
        ("Region", label(f.get("region"), REGION), x.get("region_evidence")),
        ("Strategy", labels(f.get("strategies"), STRATEGY), x.get("strategy_evidence")),
        ("Sectors", labels(f.get("primary_sectors"), SECTOR), None),
    ):
        quote = (
            f'<br><span class="mlp-quote">“{escape(ev["evidence"])}” · {ev["confidence"]}</span>'
            if ev and ev.get("evidence")
            else ""
        )
        st.markdown(f"**{name}:** {escape(value or '—')}{quote}", unsafe_allow_html=True)
    st.caption("Sectors are computed from full-time investment jobs (see the experience table).")

    if f.get("flags"):
        st.markdown('<p class="mlp-label">Flags</p>', unsafe_allow_html=True)
        for flag in f["flags"]:
            st.markdown(
                f'<span class="mlp-warn">⚠</span> {escape(str(flag))}', unsafe_allow_html=True
            )
    st.caption(f"Source: {f.get('source_file') or '—'}")
