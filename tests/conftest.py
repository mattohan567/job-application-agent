from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from job_application_agent.cli import init_workspace


REPOSITORY = Path(__file__).resolve().parents[1]


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    root = tmp_path / "job-application-agent"
    root.mkdir()
    shutil.copyfile(REPOSITORY / "config.example.yaml", root / "config.example.yaml")
    shutil.copytree(REPOSITORY / "templates", root / "templates")
    init_workspace(root)
    return root
