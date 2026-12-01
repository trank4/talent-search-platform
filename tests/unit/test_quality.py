import pytest

from resume_platform.conversion import CONVERTERS, convert_file
from resume_platform.conversion.quality import assess

_LONG_WITH_EMAIL = "x" * 1600 + " contact jane@example.com for details"


def test_pdf_with_replacement_char_routes_to_pdf():
    report = assess("Quan�ta�ve Developer " + _LONG_WITH_EMAIL, ".pdf")
    assert report.route == "pdf"
    assert report.has_replacement_char


def test_short_pdf_with_no_email_routes_to_pdf():
    report = assess("tiny", ".pdf")
    assert report.route == "pdf"
    assert "short text" in " ".join(report.reasons)
    assert "no email-like token" in report.reasons


def test_clean_docx_routes_to_markdown_with_no_reasons():
    report = assess(_LONG_WITH_EMAIL, ".docx")
    assert report.route == "markdown"
    assert report.reasons == []
    assert report.has_email


def test_lossy_docx_stays_markdown():
    # A DOCX is never re-sent as a PDF, even when lossy.
    report = assess("tiny �", ".docx")
    assert report.route == "markdown"


def test_registry_dispatches_on_suffix():
    assert {".docx", ".pdf"} <= set(CONVERTERS)


def test_convert_file_rejects_unknown_suffix(tmp_path):
    f = tmp_path / "note.txt"
    f.write_text("hello")
    with pytest.raises(ValueError, match="No converter"):
        convert_file(f)
