from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from .config import database_path, workspace_path
from .db import STATUSES, connect


ARCHIVABLE_STATUSES = {"applied", "interviewing", "skipped", "rejected", "interviewed_rejected"}


def _collision_safe(path: Path) -> Path:
    if not path.exists():
        return path
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    counter = 1
    while True:
        suffix = "" if counter == 1 else f"_{counter}"
        candidate = path.with_name(f"{path.stem}_archived_{stamp}{suffix}{path.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def _resolve(root: Path, value: str | None) -> Path | None:
    if not value:
        return None
    path = Path(value)
    return (root / path).resolve() if not path.is_absolute() else path.resolve()


def archive_materials(
    root: Path,
    *,
    statuses: Iterable[str] = ("applied", "skipped"),
    job_ids: Iterable[int] = (),
    all_generated: bool = False,
    execute: bool = False,
) -> dict[str, Any]:
    selected_statuses = list(dict.fromkeys(statuses))
    ids = list(dict.fromkeys(int(value) for value in job_ids))
    invalid = sorted(set(selected_statuses) - ARCHIVABLE_STATUSES)
    if invalid:
        raise ValueError(f"statuses cannot be archived: {', '.join(invalid)}")
    workspace = workspace_path(root)
    routes = {
        (workspace / "generated/resumes/active").resolve(): (workspace / "archive/resumes").resolve(),
        (workspace / "generated/cover_letters/active").resolve(): (workspace / "archive/cover_letters").resolve(),
    }
    candidates: list[Path] = []
    if all_generated:
        for source in routes:
            candidates.extend(path for path in source.glob("*") if path.suffix.lower() in {".tex", ".pdf"})
    else:
        path = database_path(root)
        if not path.is_file():
            raise FileNotFoundError(path)
        placeholders = ",".join("?" for _ in selected_statuses)
        parameters: list[object] = list(selected_statuses)
        id_filter = ""
        if ids:
            id_filter = f" AND j.id IN ({','.join('?' for _ in ids)})"
            parameters.extend(ids)
        with connect(path) as connection:
            rows = connection.execute(
                f"""
                SELECT j.cover_letter_path, j.tailored_resume_path, t.tailored_resume_path
                FROM jobs j
                LEFT JOIN tailored_resumes t ON t.job_id = j.id
                WHERE j.application_status IN ({placeholders}) {id_filter}
                """,
                parameters,
            ).fetchall()
        for row in rows:
            for value in row:
                candidate = _resolve(root, value)
                if candidate:
                    candidates.append(candidate)
                    counterpart = candidate.with_suffix(".tex" if candidate.suffix.lower() == ".pdf" else ".pdf")
                    candidates.append(counterpart)
    operations: list[dict[str, str]] = []
    ignored: list[str] = []
    seen: set[Path] = set()
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate in seen or not candidate.is_file():
            continue
        seen.add(candidate)
        destination_root = routes.get(candidate.parent)
        if destination_root is None:
            ignored.append(str(candidate))
            continue
        destination = _collision_safe(destination_root / candidate.name)
        operations.append({"source": str(candidate), "destination": str(destination)})
    if execute:
        for operation in operations:
            destination = Path(operation["destination"])
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(operation["source"], destination)
    return {
        "execute": execute,
        "statuses": selected_statuses,
        "job_ids": ids,
        "move_count": len(operations),
        "operations": operations,
        "ignored_non_generated_paths": ignored,
    }
