"""Parser interface and the ParseResult record (PLAN §8).

Both the sync and batch parsers return a list of ParseResult behind this one interface, so
the pipeline, cache and evals do not care which was used.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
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
    batch_id: str | None = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["data"] = self.data.model_dump(mode="json") if self.data is not None else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> ParseResult:
        data = d.get("data")
        return cls(
            doc_sha=d["doc_sha"],
            file=d["file"],
            model=d["model"],
            prompt_version=d["prompt_version"],
            route=d["route"],
            status=d["status"],
            data=ResumeExtract.model_validate(data) if data is not None else None,
            error=d.get("error"),
            usage=d.get("usage", {"input": 0, "output": 0}),
            latency_s=d.get("latency_s", 0.0),
            batch_id=d.get("batch_id"),
        )


class ResumeParser(ABC):
    @abstractmethod
    def parse(self, docs, model: str) -> list[ParseResult]: ...
