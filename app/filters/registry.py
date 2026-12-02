"""Filter sets (PLAN §12), as configured instances of the generic filter kinds.

The profile filters render once above the tabs and drive both the table and the charts;
keyword search lives inside the Candidates tab and only narrows the table.
"""

from __future__ import annotations

from app.data import CFA_GROUP, REGION, SECTOR, STRATEGY
from app.filters.base import (
    Filter,
    MultiSelectFilter,
    RangeFilter,
    TextSearchFilter,
    TriStateFilter,
)

KEYWORD = TextSearchFilter("keyword", "Keyword search")
REGION_F = MultiSelectFilter("region", "Region", column="region", options=REGION)
STRATEGY_F = MultiSelectFilter("strategy", "Strategy", column="strategies", options=STRATEGY)
SECTOR_F = MultiSelectFilter(
    "sector", "Sectors", column="primary_sectors", options=SECTOR, match_toggle=True
)
YEARS_F = RangeFilter("years", "Years (FT)", column="total_years_ft")
BUY_SIDE_F = TriStateFilter("buy_side", "Buy-side experience", column="has_buy_side")
CFA_F = MultiSelectFilter("cfa", "CFA", column="cfa_group", options=CFA_GROUP)

SHARED_FILTERS: list[Filter] = [REGION_F, STRATEGY_F, SECTOR_F, YEARS_F, BUY_SIDE_F, CFA_F]
KEYWORD_FILTERS: list[Filter] = [KEYWORD]
