"""App logic without Streamlit: filter masks, chart builders, table and detail helpers.

Synthetic candidates only (invented names and firms).
"""

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import pytest

from app.charts.base import ExperienceHistogram, KpiRow, RegionStrategyHeatmap, SectorByRegion
from app.components.detail import jobs_table, timeline_figure
from app.data import CFA_GROUP_OF, results_table, search_text
from app.filters.base import (
    ALL,
    ANY,
    FilterPanel,
    MultiSelectFilter,
    RangeFilter,
    TextSearchFilter,
    TriStateFilter,
)
from app.filters.registry import KEYWORD_FILTERS, SHARED_FILTERS
from resume_platform.taxonomy import CfaStatus


def _row(name, region, strategies, sectors, years, buy, cfa, band, review=False):
    return {
        "candidate_id": name.lower(),
        "name": name,
        "current_firm": f"{name} Capital",
        "current_title": "Analyst",
        "region": region,
        "strategies": strategies,
        "primary_sectors": sectors,
        "total_years_ft": years,
        "has_buy_side": buy,
        "cfa_status": cfa,
        "cfa_group": CFA_GROUP_OF[cfa],
        "seniority_band": band,
        "needs_review": review,
        "search_text": f"{name} healthcare long/short".lower() if "healthcare" in sectors else name,
    }


@pytest.fixture
def df():
    return pd.DataFrame(
        [
            _row(
                "Ann",
                "us",
                ["fundamental_equity"],
                ["healthcare"],
                8.0,
                True,
                "charterholder",
                "senior",
            ),
            _row("Bo", "emea", ["quant_dev"], ["generalist"], 2.0, False, "none", "junior", True),
            _row(
                "Cy",
                "apac",
                ["fundamental_equity", "credit"],
                ["healthcare", "materials"],
                5.5,
                False,
                "level2_passed",
                "mid",
            ),
        ]
    )


def _names(df, f, state):
    return list(df[f.mask(df, state)]["name"])


# --- filters -------------------------------------------------------------------------------


def test_multiselect_scalar_column(df):
    f = MultiSelectFilter("r", "Region", column="region")
    assert _names(df, f, (("us", "apac"), ANY)) == ["Ann", "Cy"]


@pytest.mark.parametrize(
    "codes, mode, expected",
    [
        (("healthcare",), ANY, ["Ann", "Cy"]),
        (("healthcare", "materials"), ANY, ["Ann", "Cy"]),
        (("healthcare", "materials"), ALL, ["Cy"]),
        (("energy",), ANY, []),
    ],
)
def test_multiselect_list_column_any_all(df, codes, mode, expected):
    f = MultiSelectFilter("s", "Sector", column="primary_sectors")
    assert _names(df, f, (codes, mode)) == expected


def test_range_filter_inclusive(df):
    f = RangeFilter("y", "Years", column="total_years_ft")
    assert _names(df, f, (2.0, 5.5)) == ["Bo", "Cy"]
    assert f.bounds(df) == (0.0, 8.0)


def test_tristate_filter(df):
    f = TriStateFilter("b", "Buy-side", column="has_buy_side")
    assert _names(df, f, True) == ["Ann"]
    assert _names(df, f, False) == ["Bo", "Cy"]


def test_text_search_requires_all_terms(df):
    f = TextSearchFilter("k", "Keyword")
    assert _names(df, f, ("healthcare",)) == ["Ann", "Cy"]
    assert _names(df, f, ("ann", "long/short")) == ["Ann"]
    assert _names(df, f, ("ann", "quant")) == []


def test_panel_ands_active_filters_and_skips_inactive(df):
    panel = FilterPanel(SHARED_FILTERS, prefix="t")
    states = {f.key: None for f in SHARED_FILTERS}
    assert len(panel.apply(df, states)) == 3
    states |= {"sector": (("healthcare",), ANY), "buy_side": False}
    assert list(panel.apply(df, states)["name"]) == ["Cy"]


@pytest.mark.parametrize(
    "groups, expected",
    [
        (("chartered",), ["Ann"]),
        (("partial",), ["Cy"]),  # level2_passed
        (("no",), ["Bo"]),
        (("chartered", "partial"), ["Ann", "Cy"]),
    ],
)
def test_cfa_filter_groups(df, groups, expected):
    f = next(f for f in SHARED_FILTERS if f.key == "cfa")
    assert _names(df, f, (groups, ANY)) == expected


def test_cfa_grouping_covers_every_status():
    assert set(CFA_GROUP_OF) == {s.value for s in CfaStatus}


def test_filter_sets():
    # profile filters are shared by both tabs; keyword search is only for the table
    assert [f.key for f in SHARED_FILTERS] == [
        "region", "strategy", "sector", "years", "buy_side", "cfa",
    ]  # fmt: skip
    assert [f.key for f in KEYWORD_FILTERS] == ["keyword"]


# --- charts --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "chart", [RegionStrategyHeatmap(), SectorByRegion(), ExperienceHistogram()]
)
@pytest.mark.parametrize("empty", [False, True])
def test_charts_build_figures(df, chart, empty):
    data = df.iloc[0:0] if empty else df
    assert isinstance(chart.build(data), go.Figure)
    assert chart.applicable(data) is not empty


def test_heatmap_counts_list_items(df):
    fig = RegionStrategyHeatmap().build(df)
    z = pd.DataFrame(fig.data[0].z, index=fig.data[0].y, columns=fig.data[0].x)
    assert z.loc["Fundamental Equity", "US"] == 1
    assert z.loc["Credit", "APAC"] == 1
    assert z.values.sum() == 4  # one per (candidate, strategy)


def test_kpi_values(df):
    kpi = KpiRow().build(df)
    assert kpi == {
        "Candidates": "3",
        "Median FT years": "5.5",
        "Buy-side": "33%",
        "CFA charterholders": "33%",
    }
    assert KpiRow().build(df.iloc[0:0])["Median FT years"] == "—"


# --- table and detail helpers ----------------------------------------------------------------


def test_results_table_uses_labels(df):
    table = results_table(df)
    assert list(table["Region"]) == ["US", "EMEA", "APAC"]
    assert table.loc[2, "Sectors"] == "Healthcare, Materials"
    assert list(table["⚠"]) == ["", "⚠", ""]


def test_search_text_collects_firms_titles_skills():
    record = {
        "features": {"name": "Ann Example", "summary": "Covers biotech."},
        "extract": {"technical_skills": ["Python"], "other_certifications": [], "education": []},
        "jobs_normalized": [{"firm": "Acme Capital", "title": "Analyst"}],
    }
    text = search_text(record)
    assert all(t in text for t in ("ann example", "biotech", "python", "acme capital", "analyst"))


_JOBS = [
    {"firm": "Acme", "title": "PM", "employment_type": "full_time", "firm_type": "hedge_fund",
     "start": "2021-03", "end": "present", "years": 4.5, "sectors": ["healthcare"]},
    {"firm": "Beta", "title": "Intern", "employment_type": "internship", "firm_type": "other",
     "start": "2019", "end": "2019", "years": 0.9, "sectors": []},
    {"firm": "Gamma", "title": "Analyst", "employment_type": "full_time", "firm_type": "other",
     "start": None, "end": None, "years": 2.0, "sectors": []},
]  # fmt: skip


def test_jobs_table_labels():
    table = jobs_table(_JOBS)
    assert list(table["Type"]) == ["Full-time", "Internship", "Full-time"]
    assert table.loc[2, "Start"] == "—"


def test_timeline_skips_duration_only_jobs():
    fig = timeline_figure(_JOBS, as_of=date(2025, 10, 1))
    assert [bar.y[0] for bar in fig.data] == ["Beta", "Acme"]  # oldest first, Gamma skipped
