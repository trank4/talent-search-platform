"""The 7 MVP filters (PLAN §12), as configured instances of the generic filter kinds."""

from __future__ import annotations

from app.data import CFA_GROUP, REGION, SECTOR, STRATEGY
from app.filters.base import (
    Filter,
    MultiSelectFilter,
    RangeFilter,
    TextSearchFilter,
    TriStateFilter,
)

FILTERS: list[Filter] = [
    TextSearchFilter("keyword", "Keyword search", "Search"),
    MultiSelectFilter("region", "Region", "Profile", column="region", options=REGION),
    MultiSelectFilter("strategy", "Strategy", "Profile", column="strategies", options=STRATEGY),
    MultiSelectFilter(
        "sector", "Sector", "Profile", column="primary_sectors", options=SECTOR, match_toggle=True
    ),
    RangeFilter("years", "Years of experience (full-time)", "Experience", column="total_years_ft"),
    TriStateFilter("buy_side", "Buy-side experience", "Experience", column="has_buy_side"),
    MultiSelectFilter("cfa", "CFA status", "Credentials", column="cfa_group", options=CFA_GROUP),
]
