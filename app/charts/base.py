"""Chart framework and the 4 MVP charts (PLAN §12).

``build`` is pure (DataFrame -> Plotly figure, or KPI values) and unit-tested, including on an
empty DataFrame; ``render`` is the only Streamlit-facing part.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import theme
from app.data import REGION, SECTOR, SENIORITY, STRATEGY


def _column(df: pd.DataFrame, name: str) -> pd.Series:
    return df[name] if name in df.columns else pd.Series([], dtype=object)


def _explode_counts(df: pd.DataFrame, list_col: str) -> pd.DataFrame:
    """(region, code) rows, one per list item, for crosstabs over list columns."""

    pairs = [
        (region, code)
        for region, codes in zip(_column(df, "region"), _column(df, list_col), strict=False)
        for code in (codes if isinstance(codes, list) else [])
    ]
    return pd.DataFrame(pairs, columns=["region", "code"])


class Chart(ABC):
    title: str = ""

    def applicable(self, df: pd.DataFrame) -> bool:
        return len(df) > 0

    @abstractmethod
    def build(self, df: pd.DataFrame) -> Any: ...

    def render(self, df: pd.DataFrame) -> None:
        st.subheader(self.title)
        if not self.applicable(df):
            st.info("No candidates match the current filters.")
            return
        st.plotly_chart(self.build(df), width="stretch", config=theme.PLOTLY_CONFIG)


class KpiRow(Chart):
    """Headline numbers; a component rather than a figure, same interface."""

    title = "Pipeline at a glance"

    def build(self, df: pd.DataFrame) -> dict[str, str]:
        n = len(df)
        years = pd.to_numeric(_column(df, "total_years_ft"), errors="coerce").dropna()
        buy = _column(df, "has_buy_side").fillna(False).astype(bool)
        cfa = _column(df, "cfa_status") == "charterholder"
        pct = (lambda s: f"{100 * s.mean():.0f}%") if n else (lambda s: "—")
        return {
            "Candidates": str(n),
            "Median FT years": f"{years.median():.1f}" if len(years) else "—",
            "Buy-side": pct(buy),
            "CFA charterholders": pct(cfa),
        }

    def render(self, df: pd.DataFrame) -> None:
        cols = st.columns(4)
        for col, (name, value) in zip(cols, self.build(df).items(), strict=True):
            col.markdown(
                f'<p class="mlp-label">{name}</p><p class="mlp-kpi">{value}</p>',
                unsafe_allow_html=True,
            )


class RegionStrategyHeatmap(Chart):
    title = "Region × strategy"

    def build(self, df: pd.DataFrame) -> go.Figure:
        pairs = _explode_counts(df, "strategies")
        grid = (
            pd.crosstab(pairs["code"], pairs["region"])
            .reindex(index=list(STRATEGY), columns=list(REGION), fill_value=0)
            .fillna(0)
            .astype(int)
        )
        fig = go.Figure(
            go.Heatmap(
                z=grid.values,
                x=[REGION[c] for c in grid.columns],
                y=[STRATEGY[c] for c in grid.index],
                text=grid.values,
                texttemplate="%{text}",
                colorscale=theme.SEQUENTIAL,
                showscale=False,
                xgap=2,
                ygap=2,
                hovertemplate="%{y} · %{x}: %{z}<extra></extra>",
            )
        )
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(side="top", showgrid=False)
        return fig.update_layout(height=360)


class SectorByRegion(Chart):
    title = "Sector coverage by region"

    def build(self, df: pd.DataFrame) -> go.Figure:
        pairs = _explode_counts(df, "primary_sectors")
        counts = (
            pd.crosstab(pairs["code"], pairs["region"])
            .reindex(index=list(SECTOR), columns=list(REGION), fill_value=0)
            .fillna(0)
        )
        counts = counts.loc[counts.sum(axis=1).sort_values().index]  # largest on top
        fig = go.Figure()
        for region in REGION:
            if counts[region].sum() == 0:
                continue
            fig.add_bar(
                y=[SECTOR[c] for c in counts.index],
                x=counts[region],
                name=REGION[region],
                orientation="h",
                marker_color=theme.REGION_COLORS[region],
            )
        fig.update_layout(
            barmode="stack", height=380, xaxis_title="Candidates", legend_traceorder="normal"
        )
        return fig


class ExperienceHistogram(Chart):
    title = "Experience distribution"

    def build(self, df: pd.DataFrame) -> go.Figure:
        """Counts per whole year (0-1, 1-2, ...) stacked by seniority band."""

        years = pd.to_numeric(_column(df, "total_years_ft"), errors="coerce")
        bins = years.dropna().floordiv(1).astype(int)
        top = int(bins.max()) + 1 if len(bins) else 1
        edges = list(range(top))
        fig = go.Figure()
        for band in SENIORITY:
            in_band = bins[_column(df, "seniority_band").reindex(bins.index) == band]
            counts = in_band.value_counts().reindex(edges, fill_value=0)
            fig.add_bar(
                x=[e + 0.5 for e in edges],
                y=counts.values,
                width=0.9,
                name=SENIORITY[band],
                marker_color=theme.SENIORITY_COLORS[band],
                customdata=[f"{e}–{e + 1}" for e in edges],
                hovertemplate="%{customdata} yrs: %{y}<extra></extra>",
            )
        fig.update_xaxes(range=[0, top], dtick=1, title_text="Full-time years")
        fig.update_yaxes(dtick=1, title_text="Candidates")
        return fig.update_layout(barmode="stack", height=320, legend_traceorder="normal")
