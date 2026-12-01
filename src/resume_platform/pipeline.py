"""End-to-end run: resumes in data/raw/ -> parse (Haiku) -> features -> data/exports/ (PLAN §3).

Plain functions, no CLI layer: run it from the IDE (Run/Debug this file) or with
    PYTHONPATH=src poetry run python -m resume_platform.pipeline
Calls the API for every resume (~2 min, cents for 10 files); there is no cache by design.
"""

from __future__ import annotations

from pathlib import Path

from .config import settings
from .conversion import convert_file
from .parsing import SyncParser
from .postprocess.features import FeatureBuilder
from .storage.exporter import build_record, export

RESUME_SUFFIXES = {".docx", ".pdf"}


def run(raw_dir: Path | None = None, out_dir: Path | None = None) -> dict[str, Path]:
    """Convert, parse and export every resume; return the written file paths."""

    raw_dir = raw_dir or settings.raw_dir
    out_dir = out_dir or settings.exports_dir
    files = sorted(p for p in raw_dir.iterdir() if p.suffix.lower() in RESUME_SUFFIXES)

    parser = SyncParser()
    builder = FeatureBuilder()
    records = []
    for i, path in enumerate(files, 1):
        doc = convert_file(path)
        result = parser.parse([doc], settings.parse_model)[0]
        print(f"[{i}/{len(files)}] {result.status:<7} {result.route:<8} {result.latency_s:4.1f}s")
        records.append(build_record(result, builder))

    paths = export(records, out_dir)
    failed = sum(r["meta"]["status"] != "ok" for r in records)
    print(f"Exported {len(records)} candidates ({failed} failed) -> {out_dir}")
    return paths


if __name__ == "__main__":
    run()
