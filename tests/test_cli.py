from __future__ import annotations

from job_application_agent.cli import build_parser


def test_scoring_decision_defaults_to_configured_threshold() -> None:
    args = build_parser().parse_args(
        ["jobs", "score", "--job-id", "1", "--grade", "B-", "--reason", "Evidence"]
    )
    assert args.qualifies is None


def test_submission_confirmation_flag_is_explicit() -> None:
    args = build_parser().parse_args(
        [
            "jobs",
            "transition",
            "--from-status",
            "ready",
            "--to-status",
            "applied",
            "--job-id",
            "1",
            "--confirmed-submission",
        ]
    )
    assert args.confirmed_submission is True


def test_reconciliation_groups_and_evidence_flag_are_explicit() -> None:
    args = build_parser().parse_args(
        [
            "jobs",
            "reconcile-rejections",
            "--applied-job-id",
            "4",
            "--interviewed-job-id",
            "7",
            "--verified-email-evidence",
            "--execute",
        ]
    )
    assert args.applied_job_ids == [4]
    assert args.interviewed_job_ids == [7]
    assert args.verified_email_evidence is True
    assert args.execute is True
