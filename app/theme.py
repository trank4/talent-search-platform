"""Design tokens, Plotly template and the small CSS layer (PLAN §13).

Why one module: components and charts never hardcode colors or fonts, so restyling the app is a
change here (plus the mirrored values in ``.streamlit/config.toml``, which Streamlit reads itself).
"""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

# --- Tokens -------------------------------------------------------------------------------
BLUE = "#1434CB"  # headings, links, rules, main data color
NAVY = "#071945"  # dark panels, heatmap high end
BLUE_2 = "#1863DC"  # secondary accent, sparingly
BLUE_LIGHT = "#A9B9EE"
TEXT = "#212121"
BG = "#FFFFFF"
SURFACE = "#F4F6FB"
GREY_1 = "#8A8F9C"
GREY_2 = "#C9CDD6"
GRID = "#E6E9F0"
WARN = "#B4570B"  # needs-review marker only

HEADING_FONT = "Prata, Georgia, serif"
BODY_FONT = "Inter, Helvetica, Arial, sans-serif"

# Restrained categorical palette; long tails are grouped into "Other" instead of new colors.
CATEGORICAL = [BLUE, NAVY, BLUE_2, BLUE_LIGHT, GREY_1, GREY_2]
SEQUENTIAL = [[0.0, BG], [0.5, BLUE], [1.0, NAVY]]
# Fixed colors per region code, so a region looks the same in every chart and filter state.
REGION_COLORS = {"us": NAVY, "emea": BLUE, "apac": BLUE_LIGHT, "unknown": GREY_2}
SENIORITY_COLORS = {"junior": BLUE_LIGHT, "mid": BLUE, "senior": NAVY}
PLOTLY_CONFIG = {"displayModeBar": False}

TEMPLATE_NAME = "millennium"

# Text-only wordmark (no logo asset): the app is a case study, not an official product.
BRAND = "Millennium"
DISCLAIMER = "All candidates are fictional sample data provided for this case study."
WORDMARK_HTML = '<p class="mlp-wordmark">Millennium</p><hr class="mlp-wordmark-rule">'


def register_plotly_template() -> None:
    """Register and activate the Plotly template so every figure shares one look."""

    pio.templates[TEMPLATE_NAME] = go.layout.Template(
        layout=go.Layout(
            font=dict(family=BODY_FONT, color=TEXT, size=13),
            title=dict(font=dict(family=HEADING_FONT, color=BLUE, size=18), x=0, xanchor="left"),
            colorway=CATEGORICAL,
            paper_bgcolor=BG,
            plot_bgcolor=BG,
            xaxis=dict(gridcolor=GRID, linecolor=GRID, zeroline=False, ticks=""),
            yaxis=dict(gridcolor=GRID, linecolor=GRID, zeroline=False, ticks=""),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
            margin=dict(l=8, r=8, t=40, b=8),
            hoverlabel=dict(font=dict(family=BODY_FONT)),
        )
    )
    pio.templates.default = TEMPLATE_NAME


# Small CSS layer for what config.toml can't express: uppercase labels, KPI tiles, thin rules,
# the navy detail header. Kept short on purpose.
CSS = f"""
<style>
h1, h2, h3 {{ color: {BLUE}; letter-spacing: 0.01em; }}
.mlp-label {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em;
  color: {GREY_1}; margin-bottom: 0.1rem; }}
.mlp-kpi {{ font-family: {HEADING_FONT}; font-size: 2.1rem; color: {BLUE}; line-height: 1.1; }}
.mlp-rule {{ border: 0; border-top: 1px solid {BLUE}; margin: 0.6rem 0 1rem 0; }}
.mlp-header {{ background: {NAVY}; color: {BG}; padding: 1rem 1.25rem; border-radius: 2px; }}
.mlp-header h3 {{ color: {BG}; margin: 0; }}
.mlp-header p {{ color: {GREY_2}; margin: 0.2rem 0 0 0; }}
.mlp-chip {{ display: inline-block; border: 1px solid {BLUE}; color: {BLUE};
  padding: 0.1rem 0.55rem; margin: 0 0.35rem 0.35rem 0; border-radius: 2px; font-size: 0.85rem; }}
.mlp-quote {{ color: {GREY_1}; font-style: italic; font-size: 0.85rem; }}
.mlp-warn {{ color: {WARN}; }}
.mlp-wordmark {{ font-family: {BODY_FONT}; font-weight: 600; font-size: 1.05rem;
  letter-spacing: 0.42em; color: {BLUE}; text-transform: uppercase; margin: 0; }}
.mlp-wordmark-rule {{ width: 3rem; border: 0; border-top: 2px solid {BLUE}; margin: 0.5rem 0 0 0; }}
.mlp-footer {{ color: {GREY_1}; font-size: 0.75rem; margin-top: 2rem; }}
</style>
"""
