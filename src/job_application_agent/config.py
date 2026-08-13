from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import yaml

from .policy import normalize_excluded_ats


DEFAULT_APPLICATION_POLICY = {
    "form_strategy": "short_only",
    "excluded_ats": [],
}


def resolve_root(value: str | Path | None = None) -> Path:
    root = Path(value or Path.cwd()).expanduser().resolve()
    if not (root / "config.example.yaml").is_file():
        raise FileNotFoundError(f"not a job-application-agent repository: {root}")
    return root


def ensure_local_config(root: Path) -> Path:
    destination = root / "config.local.yaml"
    if not destination.exists():
        shutil.copyfile(root / "config.example.yaml", destination)
    return destination


def load_config(root: Path) -> dict[str, Any]:
    path = root / "config.local.yaml"
    if not path.exists():
        path = root / "config.example.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"configuration must be a mapping: {path}")
    configured_application = data.get("application", {})
    if not isinstance(configured_application, dict):
        raise ValueError(f"application configuration must be a mapping: {path}")
    application = {**DEFAULT_APPLICATION_POLICY, **configured_application}
    strategy = str(application["form_strategy"]).strip().lower()
    if strategy not in {"short_only", "any"}:
        raise ValueError("application.form_strategy must be 'short_only' or 'any'")
    application["form_strategy"] = strategy
    application["excluded_ats"] = list(normalize_excluded_ats(application["excluded_ats"]))
    data["application"] = application
    return data


def workspace_path(root: Path, config: dict[str, Any] | None = None) -> Path:
    config = config or load_config(root)
    value = config.get("project", {}).get("workspace", "workspace")
    path = Path(str(value)).expanduser()
    return (root / path).resolve() if not path.is_absolute() else path.resolve()


def database_path(root: Path, config: dict[str, Any] | None = None) -> Path:
    return workspace_path(root, config) / "job_search.db"
