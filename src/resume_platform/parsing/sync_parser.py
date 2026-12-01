"""Synchronous parser via ``messages.parse`` (PLAN §8).

The only parser: 10 resumes parse in about a minute, so the Message Batches API is not worth its
polling complexity here. SDK retries stay on (anthropic 2.x no longer accepts `temperature`).
A result is never retried on another model -- failures are flagged for review downstream.
"""

from __future__ import annotations

import time

import anthropic

from ..config import settings
from .base import ParseResult, ResumeParser
from .prompts import SYSTEM_PROMPT, build_user_content
from .schema import ResumeExtract

MAX_TOKENS = 8192


class SyncParser(ResumeParser):
    def __init__(self, client: anthropic.Anthropic | None = None) -> None:
        # Pass a client to inject a fake in tests; otherwise build one now (needs the key).
        self.client = client or anthropic.Anthropic(api_key=settings.require_api_key())

    def parse(self, docs, model: str) -> list[ParseResult]:
        return [self._call(doc, model, settings.prompt_version) for doc in docs]

    def _call(self, doc, model: str, version: str) -> ParseResult:
        start = time.perf_counter()
        base = dict(
            doc_sha=doc.sha256,
            file=doc.path.name,
            model=model,
            prompt_version=version,
            route=doc.route,
        )
        try:
            msg = self.client.messages.parse(
                model=model,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": build_user_content(doc)}],
                output_format=ResumeExtract,
            )
        except Exception as exc:  # noqa: BLE001 - record any API/validation failure as a result
            return ParseResult(
                **base,
                status="error",
                data=None,
                error=f"{type(exc).__name__}: {exc}",
                usage={"input": 0, "output": 0},
                latency_s=time.perf_counter() - start,
            )

        usage = {"input": msg.usage.input_tokens, "output": msg.usage.output_tokens}
        latency = time.perf_counter() - start
        if msg.stop_reason == "max_tokens":
            return ParseResult(
                **base,
                status="error",
                data=None,
                error="truncated (max_tokens)",
                usage=usage,
                latency_s=latency,
            )
        if msg.parsed_output is None:
            return ParseResult(
                **base,
                status="invalid",
                data=None,
                error=f"no parsed output ({msg.stop_reason})",
                usage=usage,
                latency_s=latency,
            )
        return ParseResult(
            **base,
            status="ok",
            data=msg.parsed_output,
            error=None,
            usage=usage,
            latency_s=latency,
        )
