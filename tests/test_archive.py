from __future__ import annotations

import shutil
from pathlib import Path

from job_application_agent.archive import archive_materials


def _seed_active(project: Path) -> None:
    resume = project / "workspace/generated/resumes/active/example_resume.pdf"
    letter = project / "workspace/generated/cover_letters/active/example_letter.pdf"
    shutil.copyfile(project / "templates/resume/base_resume.pdf", resume)
    shutil.copyfile(project / "templates/cover_letter/cover_letter_template.pdf", letter)


def test_archive_is_dry_run_and_collision_safe(project: Path) -> None:
    _seed_active(project)
    preview = archive_materials(project, all_generated=True)
    assert preview["execute"] is False
    assert preview["move_count"] == 2
    assert all(Path(operation["source"]).is_file() for operation in preview["operations"])

    first = archive_materials(project, all_generated=True, execute=True)
    assert first["move_count"] == 2
    assert all(Path(operation["destination"]).is_file() for operation in first["operations"])

    _seed_active(project)
    second = archive_materials(project, all_generated=True, execute=True)
    first_destinations = {operation["destination"] for operation in first["operations"]}
    second_destinations = {operation["destination"] for operation in second["operations"]}
    assert first_destinations.isdisjoint(second_destinations)
    assert any("_archived_" in destination for destination in second_destinations)
