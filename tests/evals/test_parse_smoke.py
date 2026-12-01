"""Live parse smoke test for the M3 checkpoint (PLAN §8).

Runnable/debuggable in pytest. Calls the API, so it is marked eval + local_data and only
runs locally (with a key and the resumes present).

Run it:
    poetry run pytest tests/evals/test_parse_smoke.py -s        # -s shows the printed output
    poetry run pytest -m eval -s                                # all eval tests

Debug it in PyCharm: right-click the test -> Debug, breakpoint on the `result = ...` line.
"""

from __future__ import annotations

import pytest

from resume_platform.config import settings
from resume_platform.conversion import convert_file
from resume_platform.parsing import SyncParser

pytestmark = [pytest.mark.eval, pytest.mark.local_data]

# File names are never written in code (they are recruiter material): pick the first two
# resumes in data/raw/ at runtime. Empty when the folder is missing, so nothing is collected.
CASES = sorted(p.name for p in settings.raw_dir.glob("*") if p.suffix in {".docx", ".pdf"})[:2]


@pytest.fixture(scope="module")
def parser() -> SyncParser:
    return SyncParser()


@pytest.mark.parametrize("filename", CASES)
def test_parse_resume(filename: str, parser: SyncParser) -> None:
    doc = convert_file(settings.raw_dir / filename)

    result = parser.parse([doc], settings.parse_model)[0]  # <-- breakpoint here to step in

    print(f"\n=== {filename} ===")
    print(f"status={result.status} route={result.route} tokens={result.usage}")
    if result.data is not None:
        print(result.data.model_dump_json(indent=2))

    assert result.status == "ok", result.error
    assert result.data is not None
    assert result.data.name, "name should not be empty"
    assert result.data.jobs, "jobs should not be empty"
