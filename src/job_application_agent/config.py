from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import yaml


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
    return data


def workspace_path(root: Path, config: dict[str, Any] | None = None) -> Path:
    config = config or load_config(root)
    value = config.get("project", {}).get("workspace", "workspace")
    path = Path(str(value)).expanduser()
    return (root / path).resolve() if not path.is_absolute() else path.resolve()


def database_path(root: Path, config: dict[str, Any] | None = None) -> Path:
    return workspace_path(root, config) / "job_search.db"
