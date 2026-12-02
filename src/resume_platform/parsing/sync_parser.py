"""Synchronous parser via ``messages.parse`` (PLAN §8).

The only parser: 10 resumes parse in about a minute, so the Message Batches API is not worth its
polling complexity here. SDK retries stay on (anthropic 2.x no longer accepts `temperature`).
A result is never retried on another model -- failures are flagged for review downstream.
"""

from __future__ import annotations

import time

import anthropic

from ..config import settings
from ..conversion import ConvertedDoc
from .prompts import SYSTEM_PROMPT, build_user_content
from .result import ParseResult
from .schema import ResumeExtract

MAX_TOKENS = 8192


class SyncParser:
    """One ``messages.parse`` call per resume; a failure becomes a result, never an exception."""

    def __init__(self) -> None:
        self.client = anthropic.Anthropic(api_key=settings.require_api_key())

    def parse(self, doc: ConvertedDoc) -> ParseResult:
        start = time.perf_counter()
        data, error, usage = None, None, {"input": 0, "output": 0}
        try:
            msg = self.client.messages.parse(
                model=settings.parse_model,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": build_user_content(doc)}],
                output_format=ResumeExtract,
            )
            usage = {"input": msg.usage.input_tokens, "output": msg.usage.output_tokens}
            if msg.stop_reason == "max_tokens":
                error = "truncated (max_tokens)"
            elif msg.parsed_output is None:
                error = f"no parsed output ({msg.stop_reason})"
            else:
                data = msg.parsed_output
        except Exception as exc:  # noqa: BLE001 - record any API/validation failure as a result
            error = f"{type(exc).__name__}: {exc}"

        return ParseResult(
            doc_sha=doc.sha256,
            file=doc.path.name,
            model=settings.parse_model,
            prompt_version=settings.prompt_version,
            route=doc.route,
            status="ok" if data is not None else "error",
            data=data,
            error=error,
            usage=usage,
            latency_s=time.perf_counter() - start,
        )
