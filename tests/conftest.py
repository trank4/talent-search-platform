"""Shared test fixtures and auto-skip rules (PLAN §11).

- ``local_data`` tests need the recruiter resumes in data/raw/ -> skipped when absent.
- ``eval`` tests may call the API -> skipped when ANTHROPIC_API_KEY is not set.

So CI (no resumes, no key) runs only the offline unit tests, while locally these run.
"""

from __future__ import annotations

import pytest

from resume_platform.config import settings


def pytest_collection_modifyitems(config, items) -> None:
    raw_missing = not settings.raw_dir.exists() or not any(settings.raw_dir.iterdir())
    no_key = settings.anthropic_api_key is None
    skip_raw = pytest.mark.skip(reason="data/raw/ missing (local-only files not present)")
    skip_key = pytest.mark.skip(reason="ANTHROPIC_API_KEY not set")

    for item in items:
        if "local_data" in item.keywords and raw_missing:
            item.add_marker(skip_raw)
        if "eval" in item.keywords and no_key:
            item.add_marker(skip_key)
