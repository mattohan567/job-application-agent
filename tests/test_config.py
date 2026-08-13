from __future__ import annotations

from pathlib import Path

from job_application_agent.config import load_config


def test_example_config_uses_short_forms_without_an_ats_blocklist(project: Path) -> None:
    application = load_config(project)["application"]

    assert application["form_strategy"] == "short_only"
    assert application["excluded_ats"] == []
    assert application["require_submit_confirmation"] is True


def test_older_local_config_receives_application_policy_defaults(project: Path) -> None:
    (project / "config.local.yaml").write_text(
        "project:\n  workspace: workspace\napplication:\n  require_submit_confirmation: true\n",
        encoding="utf-8",
    )

    application = load_config(project)["application"]

    assert application["form_strategy"] == "short_only"
    assert application["excluded_ats"] == []
    assert application["require_submit_confirmation"] is True


def test_excluded_ats_values_are_normalized(project: Path) -> None:
    (project / "config.local.yaml").write_text(
        "application:\n  excluded_ats:\n    - ' WorkDay '\n    - ASHBY\n    - workday\n",
        encoding="utf-8",
    )

    assert load_config(project)["application"]["excluded_ats"] == ["workday", "ashby"]
