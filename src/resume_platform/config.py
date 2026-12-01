"""Central configuration: paths, pinned model IDs, prompt version, and thresholds.

Loaded once as the ``settings`` singleton. Values can be overridden via environment
variables or ``.env`` (pydantic-settings). The app and unit tests import this module but
never need the API key; only parsing commands do, via ``settings.require_api_key()``.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# src/resume_platform/config.py -> repo root is two parents up.
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Secrets -------------------------------------------------------------
    # From .env (ANTHROPIC_API_KEY). Optional so the app and unit tests never
    # need it; parsing commands call require_api_key() for a clear failure.
    anthropic_api_key: str | None = None

    # --- Models (pinned exactly; no "latest" aliases, per CLAUDE.md) ---------
    # NOTE: PLAN §2 says "claude-haiku-5-5", which is not a real model ID.
    # Pinned to the current Haiku (Claude 4.x family). Confirm before the M6 run.
    parse_model: str = "claude-haiku-4-5-20251001"
    # Optional model-comparison run (PLAN §11); first on the cut list.
    comparison_models: tuple[str, ...] = (
        "claude-haiku-4-5-20251001",
        "claude-sonnet-4-6",
        "claude-opus-4-8",
    )

    # --- Reproducibility -----------------------------------------------------
    prompt_version: str = "v1"
    # "Present" / "till date" resolve to this fixed date (PLAN §9), so years of
    # experience are reproducible regardless of when the pipeline runs.
    as_of_date: date = date(2025, 10, 1)

    # --- Post-processing thresholds (PLAN §9) --------------------------------
    grounding_min_ratio: int = 90  # rapidfuzz partial_ratio cutoff for evidence
    phone_min_digits: int = 8
    # Seniority: Junior < mid_min <= Mid < senior_min <= Senior.
    seniority_mid_min_years: float = 3.0
    seniority_senior_min_years: float = 7.0

    # --- Paths (override the two roots via DATA_DIR / EVALS_DIR if needed) ----
    data_dir: Path = PROJECT_ROOT / "data"
    evals_dir: Path = PROJECT_ROOT / "evals"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def interim_dir(self) -> Path:
        return self.data_dir / "interim"

    @property
    def converted_dir(self) -> Path:
        return self.interim_dir / "converted"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def gold_dir(self) -> Path:
        return self.data_dir / "gold"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def demo_dir(self) -> Path:
        return self.data_dir / "demo"

    @property
    def conversion_report(self) -> Path:
        return self.interim_dir / "conversion_report.csv"

    @property
    def run_report(self) -> Path:
        return self.interim_dir / "run_report.json"

    def require_api_key(self) -> str:
        """Return the API key or raise with setup instructions (parsing commands only)."""

        if not self.anthropic_api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key "
                "(see README -> Setup). The app and unit tests do not need it."
            )
        return self.anthropic_api_key


# USD per million tokens, as (input, output). PLACEHOLDERS — fill from
# https://www.anthropic.com/pricing before trusting any cost number (PLAN §8/§11).
# The Message Batches API applies a ~50% discount (BATCH_DISCOUNT) on both.
MODEL_PRICES: dict[str, tuple[float, float]] = {
    "claude-haiku-4-5-20251001": (0.0, 0.0),
    "claude-sonnet-4-6": (0.0, 0.0),
    "claude-opus-4-8": (0.0, 0.0),
}
BATCH_DISCOUNT: float = 0.5

settings = Settings()
