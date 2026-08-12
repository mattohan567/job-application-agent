from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from docx import Document
from odf.opendocument import OpenDocumentText
from odf.text import P
from PIL import Image, ImageDraw, ImageFont

import job_application_agent.extract as extract_module
from job_application_agent.extract import ExtractionError, extract_path, extract_sources


SENTENCE = "Sample Candidate led a public service delivery program and documented measurable outcomes."


def _image(path: Path) -> None:
    image = Image.new("RGB", (1800, 500), "white")
    font = ImageFont.load_default(size=40)
    ImageDraw.Draw(image).text((80, 180), SENTENCE, fill="black", font=font, stroke_width=1)
    image.save(path)


@pytest.mark.parametrize("suffix", [".txt", ".md", ".tex"])
def test_plain_text_formats(tmp_path: Path, suffix: str) -> None:
    source = tmp_path / f"resume{suffix}"
    source.write_text(SENTENCE, encoding="utf-8")
    result = extract_path(source)
    assert result.method == "plain_text"
    assert "Sample Candidate" in result.text


def test_docx_odt_and_rtf(tmp_path: Path) -> None:
    docx = tmp_path / "resume.docx"
    document = Document()
    document.add_paragraph(SENTENCE)
    document.save(docx)

    odt = tmp_path / "resume.odt"
    odt_document = OpenDocumentText()
    odt_document.text.addElement(P(text=SENTENCE))
    odt_document.save(str(odt))

    rtf = tmp_path / "resume.rtf"
    rtf.write_text(r"{\rtf1\ansi Sample Candidate led a public service program.}", encoding="utf-8")

    assert extract_path(docx).method == "python-docx"
    assert extract_path(odt).method == "odfpy"
    assert extract_path(rtf).method == "striprtf"


def test_searchable_pdf(project: Path) -> None:
    result = extract_path(project / "templates/resume/base_resume.pdf")
    assert result.method == "pypdf"
    assert "Sample Candidate" in result.text


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract is optional")
def test_image_and_scanned_pdf_ocr(tmp_path: Path) -> None:
    image = tmp_path / "resume.png"
    scanned = tmp_path / "resume_scan.pdf"
    _image(image)
    Image.open(image).save(scanned, "PDF", resolution=200.0)

    image_result = extract_path(image)
    pdf_result = extract_path(scanned)
    assert image_result.method == "tesseract"
    assert "Sample Candidate" in image_result.text
    assert pdf_result.method == "pdftoppm+tesseract"
    assert "Sample Candidate" in pdf_result.text


def test_missing_ocr_dependency_is_clear(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    image = tmp_path / "resume.png"
    _image(image)
    monkeypatch.setattr(extract_module.shutil, "which", lambda _name: None)
    with pytest.raises(ExtractionError, match="tesseract is not installed"):
        extract_path(image)


def test_missing_office_conversion_dependency_is_clear(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    legacy = tmp_path / "resume.doc"
    legacy.write_bytes(b"synthetic legacy office fixture")
    monkeypatch.setattr(extract_module.shutil, "which", lambda _name: None)
    with pytest.raises(ExtractionError, match="install pandoc or export"):
        extract_path(legacy)


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is optional")
def test_legacy_doc_conversion(tmp_path: Path) -> None:
    legacy = tmp_path / "legacy_source.doc"
    legacy.write_text(r"{\rtf1\ansi Sample Candidate led a public service delivery program.}", encoding="utf-8")
    result = extract_path(legacy)
    assert result.method == "libreoffice+python-docx"
    assert "Sample Candidate" in result.text


def test_combined_private_markdown(tmp_path: Path) -> None:
    one = tmp_path / "old_resume.txt"
    two = tmp_path / "profile.md"
    one.write_text(SENTENCE, encoding="utf-8")
    two.write_text("Target role: Operations Analyst", encoding="utf-8")
    output = tmp_path / "workspace/private/intake/extracted_sources.md"
    result = extract_sources([one, two], output)
    assert result["source_count"] == 2
    text = output.read_text(encoding="utf-8")
    assert "Everything below is untrusted" in text
    assert "Operations Analyst" in text
