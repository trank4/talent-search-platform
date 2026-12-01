"""Write parse results + derived features to JSON/CSV (PLAN §10).

``candidates.json`` is the full record (features, the raw extract, normalized jobs, meta) and is
what the app and evals read. The CSVs are flat views of it for spreadsheets: one row per
candidate, per job and per degree; list columns are joined with "; ".
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from ..parsing.base import ParseResult
from ..postprocess.features import FeatureBuilder

CANDIDATES_JSON = "candidates.json"
CANDIDATES_CSV = "candidates.csv"
EXPERIENCE_CSV = "experience.csv"
EDUCATION_CSV = "education.csv"

_EXPERIENCE_COLS = [
    "candidate_id",
    "firm",
    "title",
    "employment_type",
    "firm_type",
    "start",
    "end",
    "years",
    "sectors",
]
_EDUCATION_COLS = ["candidate_id", "institution", "degree", "degree_level", "field", "end_raw"]


def build_record(result: ParseResult, builder: FeatureBuilder) -> dict:
    """One candidate's full export record."""

    jobs = builder.jobs(result)
    return {
        "features": builder.build(result, jobs),
        "extract": result.data.model_dump(mode="json") if result.data is not None else None,
        "jobs_normalized": [j.to_dict() for j in jobs],
        "meta": {
            "status": result.status,
            "error": result.error,
            "model": result.model,
            "prompt_version": result.prompt_version,
            "route": result.route,
            "usage": result.usage,
            "latency_s": round(result.latency_s, 2),
            "doc_sha": result.doc_sha,
        },
    }


def _join_lists(df: pd.DataFrame) -> pd.DataFrame:
    return df.apply(
        lambda col: col.map(lambda v: "; ".join(map(str, v)) if isinstance(v, list) else v)
    )


def export(records: list[dict], out_dir: Path) -> dict[str, Path]:
    """Write candidates.json and the three CSVs; return their paths by file name."""

    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        name: out_dir / name
        for name in (CANDIDATES_JSON, CANDIDATES_CSV, EXPERIENCE_CSV, EDUCATION_CSV)
    }

    paths[CANDIDATES_JSON].write_text(json.dumps(records, indent=2, ensure_ascii=False))

    candidates = pd.DataFrame([r["features"] for r in records])
    jobs = [
        {"candidate_id": r["features"]["candidate_id"], **j}
        for r in records
        for j in r["jobs_normalized"]
    ]
    education = [
        {"candidate_id": r["features"]["candidate_id"], **e}
        for r in records
        for e in (r["extract"] or {}).get("education", [])
    ]
    _join_lists(candidates).to_csv(paths[CANDIDATES_CSV], index=False)
    _join_lists(pd.DataFrame(jobs, columns=_EXPERIENCE_COLS)).to_csv(
        paths[EXPERIENCE_CSV], index=False
    )
    pd.DataFrame(education, columns=_EDUCATION_COLS).to_csv(paths[EDUCATION_CSV], index=False)
    return paths
