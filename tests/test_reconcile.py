from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from job_application_agent.db import (
    add_job,
    database_path,
    interview_job,
    reconcile_rejections,
    record_materials,
    score_job,
    status_report,
    transition_jobs,
)


DESCRIPTION = " ".join(["Synthetic responsibilities, qualifications, and role evidence."] * 10)


def _applied(project: Path, title: str) -> int:
    job_id = int(add_job(project, company="Mailbox Example", role_title=title, description=DESCRIPTION)["job_id"])
    score_job(project, job_id, grade="A-", reasons=["One", "Two", "Three"], execute=True)
    materials = project / "workspace/materials"
    record_materials(
        project,
        job_id,
        resume_pdf=materials / "base_resume.pdf",
        cover_letter_pdf=materials / "cover_letter_template.pdf",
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


def test_reconcile_both_email_confirmed_outcomes_atomically(project: Path) -> None:
    applied = _applied(project, "No Interview")
    interviewed = _applied(project, "After Interview")
    interview_job(project, interviewed, execute=True)

    preview = reconcile_rejections(
        project,
        applied_job_ids=[applied],
        interviewed_job_ids=[interviewed],
    )
    assert preview["execute"] is False
    assert preview["matched_count"] == 2

    result = reconcile_rejections(
        project,
        applied_job_ids=[applied],
        interviewed_job_ids=[interviewed],
        verified_email_evidence=True,
        execute=True,
    )
    statuses = {row["id"]: row["application_status"] for row in result["updated_rows"]}
    assert statuses == {applied: "rejected", interviewed: "interviewed_rejected"}
    assert result["integrity_check"] == "ok"
    report = status_report(project)
    assert report["rejected_without_interview"] == 1
    assert report["rejected_after_interview"] == 1


def test_reconcile_execution_requires_evidence_attestation(project: Path) -> None:
    applied = _applied(project, "Needs Evidence")
    with pytest.raises(ValueError, match="verified matching"):
        reconcile_rejections(project, applied_job_ids=[applied], execute=True)
    assert status_report(project)["counts"]["applied"] == 1


def test_reconcile_rejects_wrong_status_without_partial_update(project: Path) -> None:
    valid = _applied(project, "Valid Applied")
    wrong = _applied(project, "Wrong Applied")
    interview_job(project, wrong, execute=True)

    with pytest.raises(ValueError, match="must currently be applied"):
        reconcile_rejections(
            project,
            applied_job_ids=[valid, wrong],
            verified_email_evidence=True,
            execute=True,
        )

    with sqlite3.connect(database_path(project)) as connection:
        rows = dict(connection.execute("SELECT id, application_status FROM jobs ORDER BY id").fetchall())
    assert rows[valid] == "applied"
    assert rows[wrong] == "interviewing"


def test_reconcile_rejects_overlap_empty_and_missing_ids(project: Path) -> None:
    applied = _applied(project, "Overlap")
    with pytest.raises(ValueError, match="at least one"):
        reconcile_rejections(project)
    with pytest.raises(ValueError, match="both rejection groups"):
        reconcile_rejections(project, applied_job_ids=[applied], interviewed_job_ids=[applied])
    with pytest.raises(ValueError, match="999999=missing"):
        reconcile_rejections(project, applied_job_ids=[999999])
