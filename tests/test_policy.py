from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from job_application_agent.config import database_path
from job_application_agent.policy import (
    assess_application_form,
    hiring_cafe_search_mode,
    is_ats_excluded,
)


@pytest.mark.parametrize(
    ("has_saved", "saved_is_simple", "expected"),
    [
        (True, True, "saved"),
        (True, False, "temporary_simple"),
        (False, False, "temporary_simple"),
    ],
)
def test_short_only_search_uses_only_simple_results(
    has_saved: bool, saved_is_simple: bool, expected: str
) -> None:
    assert (
        hiring_cafe_search_mode(
            form_strategy="short_only",
            has_relevant_saved_search=has_saved,
            saved_search_is_simple=saved_is_simple,
        )
        == expected
    )


def test_single_primary_form_is_short() -> None:
    assessment = assess_application_form(primary_data_entry_pages=1)

    assert assessment.eligible is True
    assert assessment.classification == "short"
    assert assessment.reasons == ()
    assert assessment.hold_status is None


@pytest.mark.parametrize(
    ("signals", "reason"),
    [
        ({"primary_data_entry_pages": 2}, "multiple primary data-entry pages"),
        ({"requires_account": True}, "account creation or sign-in required"),
        ({"requires_resume_reentry": True}, "manual resume re-entry required"),
        ({"requires_employment_reentry": True}, "manual employment-history re-entry required"),
        ({"requires_education_reentry": True}, "manual education-history re-entry required"),
        ({"has_lengthy_questionnaire": True}, "lengthy questionnaire required"),
        ({"requires_assessment": True}, "assessment required"),
    ],
)
def test_long_form_signals_hold_the_job_ready(signals: dict[str, object], reason: str) -> None:
    assessment = assess_application_form(**signals)

    assert assessment.eligible is False
    assert assessment.classification == "long"
    assert assessment.reasons == (reason,)
    assert assessment.hold_status == "ready"


def test_ats_exclusion_is_configurable_and_case_insensitive() -> None:
    assert is_ats_excluded("workday", []) is False
    assert is_ats_excluded("WorkDay", ["workday"]) is True
    assert is_ats_excluded("ashby", ["workday"]) is False


def test_long_form_assessment_does_not_mutate_a_ready_job(project: Path) -> None:
    database = database_path(project)
    with sqlite3.connect(database) as connection:
        cursor = connection.execute(
            """
            INSERT INTO jobs (company, role_title, date_discovered, application_status)
            VALUES ('Synthetic Company', 'Synthetic Role', '2026-08-13', 'ready')
            """
        )
        job_id = int(cursor.lastrowid)

    assessment = assess_application_form(requires_account=True)

    with sqlite3.connect(database) as connection:
        status = connection.execute(
            "SELECT application_status FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()[0]
    assert assessment.hold_status == "ready"
    assert status == "ready"
