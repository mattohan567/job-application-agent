from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from job_application_agent.documents import assert_safe_tex, build_pdf, validate_pdf


REPOSITORY = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="pdflatex unavailable")
def test_build_and_validate_shipped_templates(tmp_path: Path) -> None:
    for folder, name in (("resume", "base_resume"), ("cover_letter", "cover_letter_template")):
        tex = REPOSITORY / "templates" / folder / f"{name}.tex"
        pdf = tmp_path / f"{name}.pdf"
        result = build_pdf(tex, pdf, 1)
        assert result["pages"] == 1
        validation = validate_pdf(tex, pdf, expected_pages=1, allow_sample=True)
        assert validation["errors"] == []
        assert validation["checks"]["searchable_text"] is True


def test_unsafe_tex_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "unsafe.tex"
    source.write_text("\\documentclass{article}\\begin{document}\\write18{touch bad}\\end{document}")
    with pytest.raises(ValueError, match="unsafe TeX"):
        assert_safe_tex(source)
