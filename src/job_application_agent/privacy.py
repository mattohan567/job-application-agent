from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any


TEXT_SUFFIXES = {".md", ".txt", ".py", ".sql", ".toml", ".yaml", ".yml", ".tex", ".json", ".ini", ".cfg"}
SECRET_PATTERNS = {
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}
EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}(?!\d)")


def _tracked_files(root: Path) -> list[Path]:
    if (root / ".git").exists():
        result = subprocess.run(
            ["git", "ls-files"], cwd=root, check=False, capture_output=True, text=True
        )
        if result.returncode == 0:
            return [root / line for line in result.stdout.splitlines() if line]
    excluded = {".git", ".venv", "__pycache__", ".pytest_cache", "workspace", "build", "dist"}
    return [path for path in root.rglob("*") if path.is_file() and not any(part in excluded for part in path.parts)]


def privacy_scan(root: Path) -> dict[str, Any]:
    root = root.resolve()
    findings: list[dict[str, str]] = []
    files = _tracked_files(root)
    for path in files:
        relative = path.relative_to(root)
        relative_text = relative.as_posix()
        private_workspace_file = relative_text.startswith("workspace/") and relative_text != "workspace/README.md"
        if relative_text == "config.local.yaml" or private_workspace_file:
            findings.append({"file": relative_text, "issue": "private workspace/config is tracked"})
        if path.name == "job_search.db" or path.suffix.lower() in {".sqlite", ".sqlite3", ".db"}:
            findings.append({"file": relative_text, "issue": "database file is tracked"})
        if path.suffix.lower() == ".pdf" and not relative_text.startswith("templates/"):
            findings.append({"file": relative_text, "issue": "PDF outside the public templates directory"})
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        posix_home_marker = "/" + "Users/"
        if posix_home_marker in text or re.search(r"[A-Za-z]:\\Users\\", text):
            findings.append({"file": relative_text, "issue": "hard-coded user home path"})
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                findings.append({"file": relative_text, "issue": label})
        for email in EMAIL_PATTERN.findall(text):
            if not email.lower().endswith("@example.com"):
                findings.append({"file": relative_text, "issue": f"non-example email address: {email}"})
        for phone in PHONE_PATTERN.findall(text):
            digits = re.sub(r"\D", "", phone)
            if "555" not in digits:
                findings.append({"file": relative_text, "issue": "non-example phone number"})
    return {"ok": not findings, "scanned_files": len(files), "findings": findings}
