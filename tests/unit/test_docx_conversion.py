"""Synthetic DOCX conversion tests (no real resume text; PLAN §11/§15.1)."""

from docx import Document
from docx.oxml import parse_xml

from resume_platform.conversion import convert_file
from resume_platform.conversion.docx_converter import _walk

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"

# A paragraph whose text box is duplicated across mc:Choice and mc:Fallback, plus a table.
_BODY_XML = f"""
<w:body xmlns:w="{_W}" xmlns:mc="{_MC}">
  <w:p>
    <w:r><w:t>Intro line</w:t></w:r>
    <w:r><mc:AlternateContent>
      <mc:Choice Requires="wps"><w:txbxContent>
        <w:p><w:r><w:t>BOXED NAME</w:t></w:r></w:p>
      </w:txbxContent></mc:Choice>
      <mc:Fallback><w:txbxContent>
        <w:p><w:r><w:t>BOXED NAME</w:t></w:r></w:p>
      </w:txbxContent></mc:Fallback>
    </mc:AlternateContent></w:r>
  </w:p>
  <w:tbl>
    <w:tr>
      <w:tc><w:p><w:r><w:t>Firm</w:t></w:r></w:p></w:tc>
      <w:tc><w:p><w:r><w:t>Role</w:t></w:r></w:p></w:tc>
    </w:tr>
    <w:tr>
      <w:tc><w:p><w:r><w:t>Acme Capital</w:t></w:r></w:p></w:tc>
      <w:tc><w:p><w:r><w:t>Analyst</w:t></w:r></w:p></w:tc>
    </w:tr>
  </w:tbl>
</w:body>
"""


def test_walk_extracts_textbox_exactly_once():
    body = parse_xml(_BODY_XML)
    md = "\n\n".join(_walk(body))
    assert "Intro line" in md
    assert md.count("BOXED NAME") == 1  # mc:Choice kept, mc:Fallback skipped
    assert "| Firm | Role |" in md
    assert "| --- | --- |" in md
    assert "Acme Capital" in md


def test_convert_real_docx_file(tmp_path):
    doc = Document()
    doc.add_heading("Jane Synthetic", level=1)
    doc.add_paragraph("Reachable at jane@example.com, based in London.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Firm"
    table.cell(0, 1).text = "Role"
    table.cell(1, 0).text = "Acme Capital"
    table.cell(1, 1).text = "Analyst"
    path = tmp_path / "Jane Synthetic.docx"
    doc.save(str(path))

    result = convert_file(path)
    assert result.route == "markdown"
    assert "# Jane Synthetic" in result.markdown
    assert "jane@example.com" in result.markdown
    assert "| --- | --- |" in result.markdown
    assert result.sha256 and result.path.stem == "Jane Synthetic"
