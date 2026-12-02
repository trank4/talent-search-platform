"""ParseResult: one parse attempt per resume, kept even when it failed (PLAN §8).

Downstream code (features, exporter) depends on this record, not on how the API was called.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

from .schema import ResumeExtract

Status = Literal["ok", "invalid", "error"]


@dataclass
class ParseResult:
    doc_sha: str
    file: str
    model: str
    prompt_version: str
    route: str
    status: Status
    data: ResumeExtract | None
    error: str | None
    usage: dict[str, int]  # {"input": ..., "output": ...}
    latency_s: float

    def to_dict(self) -> dict:
        d = asdict(self)
        d["data"] = self.data.model_dump(mode="json") if self.data is not None else None
        return d
