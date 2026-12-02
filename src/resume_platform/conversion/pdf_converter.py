"""PDF -> text via pdfplumber (PLAN §5)."""

from __future__ import annotations

from pathlib import Path

import pdfplumber

from .base import ConvertedDoc, FormatConverter, file_sha256, register
from .normalize import normalize
from .quality import assess


class PdfConverter(FormatConverter):
    suffixes = (".pdf",)

    def convert(self, path: Path) -> ConvertedDoc:
        with pdfplumber.open(path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        raw = "\n\n".join(pages)

        route = assess(raw, ".pdf").route
        markdown = normalize(raw)
        return ConvertedDoc(
            path=path,
            sha256=file_sha256(path),
            markdown=markdown,
            route=route,
        )


register(PdfConverter())
