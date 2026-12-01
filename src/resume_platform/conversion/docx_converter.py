"""DOCX -> Markdown via a body-order XML walk (PLAN §5).

Off-the-shelf converters (e.g. markitdown) drop text-box content, which several of these
resumes rely on (e.g. a candidate name, section headers or a degree placed in text boxes).
So we walk the document XML in body order and emit:

- paragraphs (Heading styles become ``#`` levels),
- tables as Markdown tables,
- text-box content (``w:txbxContent``), taking only ``mc:Choice`` so it is not emitted
  twice from the ``mc:Fallback`` copy,
- section headers and footers.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

from .base import ConvertedDoc, FormatConverter, file_sha256, register
from .normalize import normalize
from .quality import assess

_P = qn("w:p")
_TBL = qn("w:tbl")
_TR = qn("w:tr")
_TC = qn("w:tc")
_T = qn("w:t")
_PPR = qn("w:pPr")
_PSTYLE = qn("w:pStyle")
_VAL = qn("w:val")
_TXBX = qn("w:txbxContent")
# python-docx's nsmap has no "mc" prefix, so spell the compatibility namespace out.
_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_FALLBACK = f"{{{_MC}}}Fallback"


def _has_ancestor(elem, tag: str) -> bool:
    node = elem.getparent()
    while node is not None:
        if node.tag == tag:
            return True
        node = node.getparent()
    return False


def _in_nested_textbox(t, p) -> bool:
    """True if ``t`` sits inside a text box that is nested within paragraph ``p``.

    Such text is emitted separately by recursing into the box, so the paragraph's own
    line must exclude it. Text in ``p`` itself (including when ``p`` is already inside a
    box) is kept, because we stop climbing at ``p``.
    """

    node = t.getparent()
    while node is not None and node is not p:
        if node.tag == _TXBX:
            return True
        node = node.getparent()
    return False


def _paragraph_text(p) -> str:
    """The paragraph's own run text, skipping fallback copies and nested text boxes."""

    parts: list[str] = []
    for t in p.iter(_T):
        if _has_ancestor(t, _FALLBACK) or _in_nested_textbox(t, p):
            continue
        parts.append(t.text or "")
    return "".join(parts)


def _heading_prefix(p) -> str:
    ppr = p.find(_PPR)
    if ppr is None:
        return ""
    pstyle = ppr.find(_PSTYLE)
    if pstyle is None:
        return ""
    val = (pstyle.get(_VAL) or "").lower()
    if val == "title":
        return "# "
    if val.startswith("heading"):
        digits = "".join(ch for ch in val if ch.isdigit())
        level = min(int(digits), 6) if digits else 1
        return "#" * level + " "
    return ""


def _render_table(tbl) -> str:
    rows: list[list[str]] = []
    for tr in tbl.findall(_TR):
        cells: list[str] = []
        for tc in tr.findall(_TC):
            text = " ".join(_paragraph_text(p) for p in tc.findall(_P)).strip()
            cells.append(text.replace("|", r"\|"))
        if cells:
            rows.append(cells)
    if not rows:
        return ""

    ncol = max(len(r) for r in rows)

    def fmt(row: list[str]) -> str:
        padded = (row + [""] * ncol)[:ncol]
        return "| " + " | ".join(padded) + " |"

    lines = [fmt(rows[0]), "| " + " | ".join(["---"] * ncol) + " |"]
    lines.extend(fmt(r) for r in rows[1:])
    return "\n".join(lines)


def _walk(parent) -> list[str]:
    """Emit Markdown blocks for a container (document body or a text box) in order."""

    blocks: list[str] = []
    for child in parent.iterchildren():
        if child.tag == _P:
            line = _paragraph_text(child).strip()
            if line:
                blocks.append(f"{_heading_prefix(child)}{line}")
            for txbx in child.iter(_TXBX):
                if _has_ancestor(txbx, _FALLBACK):
                    continue
                blocks.extend(_walk(txbx))
        elif child.tag == _TBL:
            table = _render_table(child)
            if table:
                blocks.append(table)
    return blocks


def _headers_footers(document) -> list[str]:
    blocks: list[str] = []
    for section in document.sections:
        for part in (section.header, section.footer):
            for p in part.paragraphs:
                text = p.text.strip()
                if text:
                    blocks.append(text)
    return blocks


class DocxConverter(FormatConverter):
    suffixes = (".docx",)

    def convert(self, path: Path) -> ConvertedDoc:
        document = Document(str(path))
        blocks = _headers_footers(document) + _walk(document.element.body)
        raw = "\n\n".join(blocks)

        quality = assess(raw, ".docx")
        markdown = normalize(raw)
        return ConvertedDoc(
            path=path,
            name=path.stem,
            sha256=file_sha256(path),
            suffix=".docx",
            markdown=markdown,
            char_count=len(markdown),
            quality=quality,
            route=quality.route,
            pdf_bytes=None,
        )


register(DocxConverter())
