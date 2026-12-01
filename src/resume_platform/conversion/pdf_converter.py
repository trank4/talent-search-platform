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

        quality = assess(raw, ".pdf")
        markdown = normalize(raw)
        return ConvertedDoc(
            path=path,
            name=path.stem,
            sha256=file_sha256(path),
            suffix=".pdf",
            markdown=markdown,
            char_count=len(markdown),
            quality=quality,
            route=quality.route,
            pdf_bytes=path.read_bytes() if quality.route == "pdf" else None,
        )


register(PdfConverter())
