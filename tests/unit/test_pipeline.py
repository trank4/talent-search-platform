"""pipeline.run wiring, offline: conversion and the parser are replaced with fakes."""

from types import SimpleNamespace

import pandas as pd

from resume_platform import pipeline
from tests.synthetic import make_job, make_result


class _FakeParser:
    def parse(self, docs, model):
        return [make_result([make_job(start="2020", end="Present")])]


def test_run_exports_one_candidate_per_resume(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    for name in ("a.docx", "b.pdf", "notes.txt"):  # .txt is not a resume and is skipped
        (raw / name).write_text("x")
    monkeypatch.setattr(pipeline, "convert_file", lambda p: SimpleNamespace(path=p))
    monkeypatch.setattr(pipeline, "SyncParser", _FakeParser)

    paths = pipeline.run(raw, tmp_path / "out")

    assert len(pd.read_csv(paths["candidates.csv"])) == 2
