"""Filter framework (PLAN §12): one base class, four generic kinds, configured in registry.py.

Each filter's ``render`` draws a widget and returns its *state*, or ``None`` when it filters
nothing. ``mask`` is pure (DataFrame + state -> boolean Series) so it is unit-tested without
Streamlit. A ``FilterPanel`` lays its filters out in a row inside a tab and ANDs the active
masks; each panel has its own key prefix, so the same filter can appear in several tabs.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import pandas as pd
import streamlit as st

ANY, ALL = "Any", "All"


def _all_true(df: pd.DataFrame) -> pd.Series:
    return pd.Series(True, index=df.index)


@dataclass
class Filter(ABC):
    key: str
    label: str

    @abstractmethod
    def render(self, df: pd.DataFrame, wkey: str) -> Any:
        """Draw the widget; return its state, or None when inactive."""

    @abstractmethod
    def mask(self, df: pd.DataFrame, state: Any) -> pd.Series:
        """Rows that pass, for an active state."""

    def is_active(self, state: Any) -> bool:
        return state is not None

    def widget_keys(self, wkey: str) -> list[str]:
        """Session-state keys this filter's widgets use (for "Clear")."""

        return [wkey]


@dataclass
class MultiSelectFilter(Filter):
    """Pick codes from a fixed option map. Works on scalar or list columns.

    State: ``(codes, mode)``; mode "Any" = at least one selected code, "All" = every one
    (only meaningful for list columns, shown when ``match_toggle`` is on).
    """

    column: str = ""
    options: dict[str, str] | None = None
    match_toggle: bool = False

    def render(self, df: pd.DataFrame, wkey: str) -> Any:
        opts = self.options or {}
        codes = st.multiselect(
            self.label, list(opts), format_func=lambda c: opts.get(c, c), key=wkey
        )
        mode = ANY
        if self.match_toggle and len(codes) > 1:
            mode = st.radio("Match", [ANY, ALL], horizontal=True, key=f"{wkey}_mode")
        return (tuple(codes), mode) if codes else None

    def mask(self, df: pd.DataFrame, state: Any) -> pd.Series:
        codes, mode = state
        wanted = set(codes)

        def keep(value) -> bool:
            have = set(value) if isinstance(value, list | tuple | set) else {value}
            return wanted <= have if mode == ALL else bool(wanted & have)

        return df[self.column].map(keep).astype(bool)

    def widget_keys(self, wkey: str) -> list[str]:
        return [wkey, f"{wkey}_mode"]


@dataclass
class RangeFilter(Filter):
    """Numeric slider between 0 and the data maximum. State: ``(low, high)``."""

    column: str = ""
    step: float = 0.5

    def bounds(self, df: pd.DataFrame) -> tuple[float, float]:
        values = pd.to_numeric(df[self.column], errors="coerce").dropna()
        high = float(values.max()) if len(values) else 0.0
        return 0.0, float(-(-high // self.step) * self.step) or self.step

    def render(self, df: pd.DataFrame, wkey: str) -> Any:
        low, high = self.bounds(df)
        chosen = st.slider(self.label, low, high, (low, high), self.step, key=wkey)
        return None if tuple(chosen) == (low, high) else tuple(chosen)

    def mask(self, df: pd.DataFrame, state: Any) -> pd.Series:
        low, high = state
        values = pd.to_numeric(df[self.column], errors="coerce")
        return values.between(low, high).fillna(False).astype(bool)


@dataclass
class TriStateFilter(Filter):
    """Any / Yes / No on a boolean column. State: ``True`` or ``False``."""

    column: str = ""

    def render(self, df: pd.DataFrame, wkey: str) -> Any:
        choice = st.radio(self.label, [ANY, "Yes", "No"], horizontal=True, key=wkey)
        return None if choice == ANY else choice == "Yes"

    def mask(self, df: pd.DataFrame, state: Any) -> pd.Series:
        return df[self.column].fillna(False).astype(bool) == state


@dataclass
class TextSearchFilter(Filter):
    """Case-insensitive keyword search; every term must appear. State: tuple of terms."""

    column: str = "search_text"

    def render(self, df: pd.DataFrame, wkey: str) -> Any:
        text = st.text_input(
            self.label,
            key=wkey,
            placeholder="Name, firm, title, skill, school… e.g. healthcare analyst",
        )
        terms = tuple(t for t in text.lower().split() if t)
        return terms or None

    def mask(self, df: pd.DataFrame, state: Any) -> pd.Series:
        text = df[self.column].fillna("").str.lower()
        result = _all_true(df)
        for term in state:
            result &= text.str.contains(term, regex=False)
        return result


class FilterPanel:
    """A group of filters: text search full width, the rest in one row; ANDs their masks.

    ``show_status`` adds the "N filters active · Clear filters" line under the row.
    """

    def __init__(self, filters: list[Filter], prefix: str, show_status: bool = True) -> None:
        self.filters = filters
        self.prefix = prefix
        self.show_status = show_status

    def wkey(self, f: Filter) -> str:
        return f"{self.prefix}_{f.key}"

    def apply(self, df: pd.DataFrame, states: dict[str, Any]) -> pd.DataFrame:
        """Pure: keep rows passing every active filter."""

        result = _all_true(df)
        for f in self.filters:
            state = states.get(f.key)
            if f.is_active(state):
                result &= f.mask(df, state)
        return df[result]

    def _clear(self) -> None:
        for f in self.filters:
            for key in f.widget_keys(self.wkey(f)):
                st.session_state.pop(key, None)

    def render(self, df: pd.DataFrame) -> dict[str, Any]:
        states: dict[str, Any] = {}
        searches = [f for f in self.filters if isinstance(f, TextSearchFilter)]
        others = [f for f in self.filters if not isinstance(f, TextSearchFilter)]
        for f in searches:
            states[f.key] = f.render(df, self.wkey(f))
        if others:
            for col, f in zip(st.columns(len(others)), others, strict=True):
                with col:
                    states[f.key] = f.render(df, self.wkey(f))
        if not self.show_status:
            return states
        active = sum(f.is_active(states[f.key]) for f in self.filters)
        left, right = st.columns([6, 1], vertical_alignment="center")
        left.markdown(
            f'<p class="mlp-label">{active} filter{"" if active == 1 else "s"} active</p>',
            unsafe_allow_html=True,
        )
        right.button(
            "Clear filters", key=f"{self.prefix}_clear", on_click=self._clear, disabled=not active
        )
        return states
