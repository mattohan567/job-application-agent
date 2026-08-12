from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Iterable

from pypdf import PdfReader


ARTIFACT_SUFFIXES = (".aux", ".log", ".out", ".fls", ".fdb_latexmk", ".synctex.gz")
FORBIDDEN_TEX = (r"\write18", r"\openout", r"\openin", r"\read", r"\include{")
UNRESOLVED_PATTERNS = (r"\bVERIFY\b", r"<<[^>]+>>", r"\{\{[^}]+\}\}")


def pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def page_count(path: Path) -> int:
    return len(PdfReader(str(path)).pages)


def assert_safe_tex(source: Path) -> None:
    text = source.read_text(encoding="utf-8", errors="replace")
    compact = text.replace(" ", "").lower()
    found = [token for token in FORBIDDEN_TEX if token.lower() in compact]
    inputs = re.findall(r"\\input\s*\{([^}]+)\}", text, flags=re.IGNORECASE)
    unexpected_inputs = [value for value in inputs if value.strip() != "glyphtounicode"]
    if found or unexpected_inputs:
        details = [*found, *(f"unexpected input: {item}" for item in unexpected_inputs)]
        raise ValueError(f"refusing unsafe TeX source ({', '.join(details)}): {source}")


def build_pdf(source: Path, output: Path, expected_pages: int = 1) -> dict[str, Any]:
    source = source.expanduser().resolve()
    output = output.expanduser().resolve()
    if source.suffix.lower() != ".tex" or not source.is_file():
        raise FileNotFoundError(f"source must be an existing TeX file: {source}")
    if output.suffix.lower() != ".pdf":
        raise ValueError("output must end in .pdf")
    if expected_pages < 1:
        raise ValueError("expected pages must be positive")
    assert_safe_tex(source)
    pdflatex = shutil.which("pdflatex")
    if not pdflatex:
        raise RuntimeError("pdflatex is required; install MacTeX or TeX Live")
    output.parent.mkdir(parents=True, exist_ok=True)
    previous = output.stat().st_mtime_ns if output.exists() else None
    started = time.time_ns()
    command = [
        pdflatex,
        "-no-shell-escape",
        "-interaction=batchmode",
        "-halt-on-error",
        "-file-line-error",
        f"-output-directory={output.parent}",
        f"-jobname={output.stem}",
        str(source),
    ]
    result = subprocess.run(command, cwd=source.parent, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        log_path = output.parent / f"{output.stem}.log"
        raise RuntimeError(f"pdflatex failed for {source}; inspect {log_path}")
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"pdflatex did not create {output}")
    if output.stat().st_mtime_ns < started - 2_000_000_000:
        raise RuntimeError("output PDF does not appear freshly compiled")
    if previous is not None and output.stat().st_mtime_ns <= previous:
        raise RuntimeError("output timestamp did not advance")
    pages = page_count(output)
    if pages != expected_pages:
        raise RuntimeError(f"expected {expected_pages} page(s), found {pages}: {output}")
    removed: list[str] = []
    for suffix in ARTIFACT_SUFFIXES:
        artifact = output.parent / f"{output.stem}{suffix}"
        if artifact.is_file():
            artifact.unlink()
            removed.append(str(artifact))
    return {
        "source": str(source),
        "output": str(output),
        "pages": pages,
        "bytes": output.stat().st_size,
        "artifacts_removed": removed,
    }


def validate_pdf(
    tex: Path,
    pdf: Path,
    *,
    expected_pages: int = 1,
    evidence_paths: Iterable[Path] = (),
    required_text: Iterable[str] = (),
    allow_sample: bool = False,
) -> dict[str, Any]:
    tex = tex.expanduser().resolve()
    pdf = pdf.expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, Any] = {}
    if not tex.is_file():
        errors.append(f"TeX file missing: {tex}")
    else:
        try:
            assert_safe_tex(tex)
            checks["safe_tex"] = True
        except ValueError as error:
            errors.append(str(error))
            checks["safe_tex"] = False
    if not pdf.is_file():
        errors.append(f"PDF file missing: {pdf}")
        return {"tex": str(tex), "pdf": str(pdf), "errors": errors, "warnings": warnings, "checks": checks}
    pages = page_count(pdf)
    checks["pages"] = pages
    if pages != expected_pages:
        errors.append(f"expected {expected_pages} page(s), found {pages}")
    text = pdf_text(pdf)
    checks["text_characters"] = len(text.strip())
    if len(text.strip()) < 100:
        errors.append("PDF does not contain enough searchable text")
    if not allow_sample:
        unresolved = [pattern for pattern in UNRESOLVED_PATTERNS if re.search(pattern, text)]
        if unresolved:
            errors.append("PDF contains unresolved VERIFY/template markers")
    for value in required_text:
        if value not in text:
            errors.append(f"required text missing from PDF: {value}")
    evidence = "\n".join(
        path.expanduser().read_text(encoding="utf-8", errors="replace")
        for path in evidence_paths
        if path.expanduser().is_file()
    )
    numeric_claims = sorted(set(re.findall(r"\b\d[\d,.]*%?\b", text)))
    unsupported = [claim for claim in numeric_claims if evidence and claim not in evidence]
    if unsupported:
        warnings.append(f"numeric claims not found verbatim in supplied evidence: {', '.join(unsupported[:12])}")
    checks["numeric_claim_count"] = len(numeric_claims)
    checks["searchable_text"] = len(text.strip()) >= 100
    return {"tex": str(tex), "pdf": str(pdf), "errors": errors, "warnings": warnings, "checks": checks}
