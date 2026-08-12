from __future__ import annotations

import shutil
from pathlib import Path

from job_application_agent.archive import archive_materials
from job_application_agent.db import (
    add_job,
    interview_job,
    record_materials,
    reject_job,
    score_job,
    status_report,
    transition_jobs,
)
from job_application_agent.documents import build_pdf, validate_pdf
from job_application_agent.extract import extract_sources


DESCRIPTION = " ".join(
    ["Coordinate programs, analyze operations, document processes, and communicate with stakeholders."] * 8
)


def _submitted_job(project: Path, title: str) -> int:
    job_id = int(
        add_job(project, company="Synthetic Employer", role_title=title, description=DESCRIPTION)["job_id"]
    )
    score_job(
        project,
        job_id,
        grade="A-",
        reasons=["Program evidence", "Analysis evidence", "Compatible location"],
        execute=True,
    )

    key = f"Synthetic_Employer_{title.replace(' ', '_')}_{job_id}"
    resume_tex = project / f"workspace/generated/resumes/active/resume_{key}.tex"
    resume_pdf = resume_tex.with_suffix(".pdf")
    letter_tex = project / f"workspace/generated/cover_letters/active/cover_letter_{key}.tex"
    letter_pdf = letter_tex.with_suffix(".pdf")
    shutil.copyfile(project / "templates/resume/base_resume.tex", resume_tex)
    shutil.copyfile(project / "templates/cover_letter/cover_letter_template.tex", letter_tex)
    build_pdf(resume_tex, resume_pdf)
    build_pdf(letter_tex, letter_pdf)
    assert not validate_pdf(resume_tex, resume_pdf, allow_sample=True)["errors"]
    assert not validate_pdf(letter_tex, letter_pdf, allow_sample=True)["errors"]

    record_materials(
        project,
        job_id,
        resume_pdf=resume_pdf,
        cover_letter_pdf=letter_pdf,
        resume_tex=resume_tex,
        rationale="Synthetic integration flow",
        execute=True,
    )
    transition_jobs(
        project,
        from_statuses=["ready"],
        to_status="applied",
        job_ids=[job_id],
        confirmed_submission=True,
        execute=True,
    )
    return job_id


def test_onboarding_to_both_rejection_outcomes(project: Path) -> None:
    old_resume = project / "workspace/private/intake/old_resume.txt"
    old_resume.write_text(
        "Sample Candidate coordinated service programs and analyzed operating data.",
        encoding="utf-8",
    )
    extracted = project / "workspace/private/intake/extracted_sources.md"
    assert extract_sources([old_resume], extracted)["source_count"] == 1

    ordinary = _submitted_job(project, "Operations Analyst One")
    interviewed = _submitted_job(project, "Operations Analyst Two")
    reject_job(project, ordinary, execute=True)
    interview_job(project, interviewed, execute=True)
    reject_job(project, interviewed, interviewed=True, execute=True)

    report = status_report(project)
    assert report["submitted_total"] == 2
    assert report["rejected_without_interview"] == 1
    assert report["rejected_after_interview"] == 1
    archive = archive_materials(
        project,
        statuses=["rejected", "interviewed_rejected"],
        job_ids=[ordinary, interviewed],
        execute=True,
    )
    assert archive["move_count"] == 8
