from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from job_application_agent.db import (
    add_job,
    database_path,
    interview_job,
    record_materials,
    reject_job,
    score_job,
    status_report,
    transition_jobs,
)


DESCRIPTION = " ".join(["A complete synthetic job description with responsibilities and qualifications."] * 8)


def _add(project: Path, title: str) -> int:
    result = add_job(project, company="Example Company", role_title=title, description=DESCRIPTION)
    return int(result["job_id"])


def _ready(project: Path, title: str) -> int:
    job_id = _add(project, title)
    score_job(project, job_id, grade="A-", reasons=["Strong evidence", "Right level", "Location works"], execute=True)
    workspace = project / "workspace/materials"
    record_materials(
        project,
        job_id,
        resume_pdf=workspace / "base_resume.pdf",
        cover_letter_pdf=workspace / "cover_letter_template.pdf",
        execute=True,
    )
    return job_id


def test_duplicate_and_scoring(project: Path) -> None:
    job_id = _add(project, "Program Analyst")
    duplicate = add_job(project, company="Example Company", role_title="Program Analyst", description=DESCRIPTION)
    assert duplicate["inserted"] is False
    preview = score_job(project, job_id, grade="B+", reasons=["One", "Two", "Three"])
    assert preview["target_status"] == "discovered"
    score_job(project, job_id, grade="B+", reasons=["One", "Two", "Three"], execute=True)
    assert status_report(project)["counts"]["discovered"] == 1


def test_interviewed_rejection_lifecycle(project: Path) -> None:
    job_id = _ready(project, "Interview Track")
    transition_jobs(
        project,
        from_statuses=["ready"],
        to_status="applied",
        job_ids=[job_id],
        confirmed_submission=True,
        execute=True,
    )
    interview_job(project, job_id, execute=True)
    result = reject_job(project, job_id, interviewed=True, execute=True)
    assert result["updated_job"]["application_status"] == "interviewed_rejected"
    report = status_report(project)
    assert report["submitted_total"] == 1
    assert report["interview_total"] == 1
    assert report["rejected_after_interview"] == 1


def test_regular_rejection_and_invalid_source(project: Path) -> None:
    job_id = _ready(project, "No Interview Track")
    with pytest.raises(ValueError, match="must be applied"):
        reject_job(project, job_id, execute=True)
    with pytest.raises(ValueError, match="visible submission confirmation"):
        transition_jobs(project, from_statuses=["ready"], to_status="applied", job_ids=[job_id], execute=True)
    transition_jobs(
        project,
        from_statuses=["ready"],
        to_status="applied",
        job_ids=[job_id],
        confirmed_submission=True,
        execute=True,
    )
    result = reject_job(project, job_id, execute=True)
    assert result["updated_job"]["application_status"] == "rejected"


def test_post_submit_states_are_bulk_protected(project: Path) -> None:
    job_id = _ready(project, "Protected Track")
    transition_jobs(
        project,
        from_statuses=["ready"],
        to_status="applied",
        job_ids=[job_id],
        confirmed_submission=True,
        execute=True,
    )
    with pytest.raises(ValueError, match="protected bulk source"):
        transition_jobs(project, from_statuses=["applied"], to_status="skipped", job_ids=[job_id], execute=True)
    interview_job(project, job_id, execute=True)
    with pytest.raises(ValueError, match="protected bulk source"):
        transition_jobs(project, from_statuses=["interviewing"], to_status="skipped", job_ids=[job_id], execute=True)


def test_both_rejection_outcomes_are_terminal_and_reported_separately(project: Path) -> None:
    ordinary = _ready(project, "Ordinary Rejection")
    interviewed = _ready(project, "Interviewed Rejection")
    for job_id in (ordinary, interviewed):
        transition_jobs(
            project,
            from_statuses=["ready"],
            to_status="applied",
            job_ids=[job_id],
            confirmed_submission=True,
            execute=True,
        )
    reject_job(project, ordinary, execute=True)
    interview_job(project, interviewed, execute=True)
    reject_job(project, interviewed, interviewed=True, execute=True)

    for status, job_id in (("rejected", ordinary), ("interviewed_rejected", interviewed)):
        with pytest.raises(ValueError, match="protected bulk source"):
            transition_jobs(project, from_statuses=[status], to_status="skipped", job_ids=[job_id])

    report = status_report(project)
    assert report["submitted_total"] == 2
    assert report["rejected_without_interview"] == 1
    assert report["rejected_after_interview"] == 1
    assert report["interview_total"] == 1


def test_interview_requires_applied_and_interviewed_rejection_requires_interviewing(project: Path) -> None:
    ready = _ready(project, "Wrong Interview Source")
    with pytest.raises(ValueError, match="must be applied"):
        interview_job(project, ready, execute=True)
    with pytest.raises(ValueError, match="must be interviewing"):
        reject_job(project, ready, interviewed=True, execute=True)


def test_database_integrity(project: Path) -> None:
    with sqlite3.connect(database_path(project)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
