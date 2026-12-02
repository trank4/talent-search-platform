"""Read-side access to exported candidates for the app (PLAN §10).

The app depends only on ``CandidateRepository``. Subclasses only say where the records come
from (the local export file, or the packed copy kept in Streamlit secrets for the deployed app),
and the base class builds the DataFrames. Deliberately imports nothing from ``parsing`` so the
deployed app runs with the main dependencies only (no ``anthropic``).
"""

from __future__ import annotations

import base64
import gzip
import json
from abc import ABC, abstractmethod
from functools import cached_property
from pathlib import Path

import pandas as pd

from ..config import settings

# Streamlit secrets key holding the packed candidates.json on the deployed app.
SECRET_KEY = "candidates_gz_b64"


def pack(raw: bytes) -> str:
    """gzip + base64, so candidates.json fits in one Streamlit secret string."""

    return base64.b64encode(gzip.compress(raw)).decode("ascii")


def unpack(packed: str) -> list[dict]:
    return json.loads(gzip.decompress(base64.b64decode(packed)))


class CandidateRepository(ABC):
    @abstractmethod
    def load_records(self) -> list[dict]:
        """Return the records as written to candidates.json."""

    @cached_property
    def records(self) -> list[dict]:
        return self.load_records()

    def candidates(self) -> pd.DataFrame:
        """One row per candidate; list columns stay Python lists (for the filters)."""

        return pd.DataFrame([r["features"] for r in self.records])

    def experience(self) -> pd.DataFrame:
        """One row per job, keyed by candidate_id."""

        rows = [
            {"candidate_id": r["features"]["candidate_id"], **j}
            for r in self.records
            for j in r["jobs_normalized"]
        ]
        return pd.DataFrame(rows)

    def get(self, candidate_id: str) -> dict:
        """The full record for the detail panel; KeyError if unknown."""

        for r in self.records:
            if r["features"]["candidate_id"] == candidate_id:
                return r
        raise KeyError(candidate_id)


class JsonRepository(CandidateRepository):
    """Local development: reads data/exports/candidates.json."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or settings.exports_dir / "candidates.json"

    def load_records(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8"))


class PackedRepository(CandidateRepository):
    """Deployed app: candidates.json packed into a Streamlit secret (no data files in the repo)."""

    def __init__(self, packed: str) -> None:
        self.packed = packed

    def load_records(self) -> list[dict]:
        return unpack(self.packed)
