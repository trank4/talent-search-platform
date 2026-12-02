"""The MVP charts shown on the Insights tab, in display order (PLAN §12)."""

from __future__ import annotations

from app.charts.base import (
    Chart,
    ExperienceHistogram,
    KpiRow,
    RegionStrategyHeatmap,
    SectorByRegion,
)

KPI = KpiRow()
CHARTS: list[Chart] = [RegionStrategyHeatmap(), SectorByRegion(), ExperienceHistogram()]
