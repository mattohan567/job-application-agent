from __future__ import annotations

from pathlib import Path

from job_application_agent.privacy import privacy_scan


def test_clean_public_tree(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("Contact sample.candidate@example.com or +1 (555) 010-2040.\n")
    result = privacy_scan(tmp_path)
    assert result["ok"] is True


def test_private_data_is_flagged(tmp_path: Path) -> None:
    email = "person" + "@" + "private.test"
    home = "/" + "Users/private-user/secret"
    (tmp_path / "notes.md").write_text(f"{email}\n{home}\n")
    result = privacy_scan(tmp_path)
    assert result["ok"] is False
    assert len(result["findings"]) >= 2
