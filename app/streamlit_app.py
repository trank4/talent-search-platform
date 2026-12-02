"""Resume search app for the BD team (PLAN §12). Run: poetry run streamlit run app/streamlit_app.py

Reads exported candidates through a ``CandidateRepository``; never parses or calls the API.
Data source: the local export file if present, else the packed copy in Streamlit secrets (deploy).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Streamlit runs this file as a script; make `app` and `resume_platform` importable without
# relying on the (flaky) editable install.
ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app import theme  # noqa: E402
from app.charts.registry import CHARTS, KPI  # noqa: E402
from app.components import detail  # noqa: E402
from app.data import candidates_frame, results_table  # noqa: E402
from app.filters.base import FilterPanel  # noqa: E402
from app.filters.registry import KEYWORD_FILTERS, SHARED_FILTERS  # noqa: E402
from resume_platform.storage.repository import (  # noqa: E402
    SECRET_KEY,
    CandidateRepository,
    JsonRepository,
    PackedRepository,
)


def _secret() -> str | None:
    try:
        return st.secrets.get(SECRET_KEY)
    except FileNotFoundError:  # no secrets file at all (local run without one)
        return None


@st.cache_resource
def repository() -> CandidateRepository | None:
    local = JsonRepository()
    if local.path.exists():
        return local
    packed = _secret()
    return PackedRepository(packed) if packed else None


@st.cache_data
def load_candidates() -> pd.DataFrame:
    return candidates_frame(repository())


SHARED_PANEL = FilterPanel(SHARED_FILTERS, prefix="shared")
KEYWORD_PANEL = FilterPanel(KEYWORD_FILTERS, prefix="keyword", show_status=False)


def candidates_tab(shared: pd.DataFrame, total: int) -> None:
    df = KEYWORD_PANEL.apply(shared, KEYWORD_PANEL.render(shared))
    st.markdown(f'<p class="mlp-label">{len(df)} of {total} candidates</p>', unsafe_allow_html=True)
    if df.empty:
        st.info("No candidates match the current filters. Try clearing some filters.")
        return
    event = st.dataframe(
        results_table(df),
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        key="results",
        column_config={
            "⚠": st.column_config.TextColumn(width="small", help="Needs review"),
            "Years (FT)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    rows = event.selection.rows
    st.markdown('<hr class="mlp-rule">', unsafe_allow_html=True)
    if not rows:
        st.caption("Select a row to see the candidate's details.")
        return
    detail.render(repository().get(df.iloc[rows[0]]["candidate_id"]))


def insights_tab(df: pd.DataFrame) -> None:
    KPI.render(df)
    st.markdown('<hr class="mlp-rule">', unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        CHARTS[0].render(df)
    with right:
        CHARTS[1].render(df)
    CHARTS[2].render(df)


def main() -> None:
    st.set_page_config(page_title=f"{theme.BRAND} · Candidate Search", page_icon="◆", layout="wide")
    theme.register_plotly_template()
    st.markdown(theme.CSS, unsafe_allow_html=True)

    st.markdown(theme.WORDMARK_HTML, unsafe_allow_html=True)
    st.title("Candidate Search")
    st.markdown(
        '<p class="mlp-label">Business Development · investment talent pipeline</p>',
        unsafe_allow_html=True,
    )

    st.caption(theme.DISCLAIMER)

    if repository() is None:
        st.error("No candidate data: run the pipeline, or add the packed secret (see README).")
        st.stop()
    df = load_candidates()
    shared = SHARED_PANEL.apply(df, SHARED_PANEL.render(df))  # drives both tabs

    candidates, insights = st.tabs(["Candidates", "Insights"])
    with candidates:
        candidates_tab(shared, total=len(df))
    with insights:
        insights_tab(shared)

    st.markdown(
        '<p class="mlp-footer">Case study prototype — not an official Millennium application.</p>',
        unsafe_allow_html=True,
    )


main()
