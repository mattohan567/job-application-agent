from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit, urlunsplit

from .config import database_path, load_config, workspace_path


STATUSES = (
    "unscored",
    "discovered",
    "ready",
    "applied",
    "interviewing",
    "skipped",
    "rejected",
    "interviewed_rejected",
)

GRADES = ("A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F")

PROTECTED_BULK_SOURCES = {"applied", "interviewing", "rejected", "interviewed_rejected"}
TERMINAL_STATUSES = {"skipped", "rejected", "interviewed_rejected"}
ALLOWED_BULK_TRANSITIONS = {
    "unscored": {"discovered", "skipped"},
    "discovered": {"ready", "skipped"},
    "ready": {"applied", "skipped"},
}


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def normalize_url(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    parsed = urlsplit(value)
    return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"), "", ""))


def init_database(root: Path) -> dict[str, Any]:
    config = load_config(root)
    workspace = workspace_path(root, config)
    workspace.mkdir(parents=True, exist_ok=True)
    path = database_path(root, config)
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with connect(path) as connection:
        connection.executescript(schema)
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    return {"database": str(path), "created": True, "integrity_check": integrity}


def _require_database(root: Path) -> Path:
    path = database_path(root)
    if not path.is_file():
        raise FileNotFoundError(f"database does not exist; run job-agent init: {path}")
    return path


def add_job(
    root: Path,
    *,
    company: str,
    role_title: str,
    description: str,
    link: str = "",
    date_posted: str = "",
    location: str = "",
    salary: str = "",
    ats_type: str = "unknown",
    date_discovered: str | None = None,
) -> dict[str, Any]:
    company = company.strip()
    role_title = role_title.strip()
    description = description.strip()
    link = normalize_url(link)
    if not company or not role_title:
        raise ValueError("company and role title are required")
    if not description:
        raise ValueError("the full job description is required")

    path = _require_database(root)
    discovered = date_discovered or date.today().isoformat()
    warnings = [] if len(description) >= 200 else [f"description is only {len(description)} characters"]
    with connect(path) as connection:
        duplicate = connection.execute(
            """
            SELECT id, company, role_title, link, application_status
            FROM jobs
            WHERE (? <> '' AND link = ?)
               OR (company = ? AND role_title = ?)
            ORDER BY id
            LIMIT 1
            """,
            (link, link, company, role_title),
        ).fetchone()
        if duplicate:
            return {"inserted": False, "duplicate": dict(duplicate), "warnings": warnings}
        cursor = connection.execute(
            """
            INSERT INTO jobs (
                company, role_title, link, description, date_posted,
                date_discovered, location, salary, recommended_resume,
                ats_type, application_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Base', ?, 'unscored')
            """,
            (company, role_title, link, description, date_posted, discovered, location, salary, ats_type),
        )
        job_id = int(cursor.lastrowid)
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    return {
        "inserted": True,
        "job_id": job_id,
        "company": company,
        "role_title": role_title,
        "description_characters": len(description),
        "integrity_check": integrity,
        "warnings": warnings,
    }


def status_report(root: Path, connection: sqlite3.Connection | None = None) -> dict[str, Any]:
    owned = connection is None
    conn = connection or connect(_require_database(root))
    try:
        raw = {
            row["application_status"]: row["count"]
            for row in conn.execute(
                "SELECT application_status, COUNT(*) AS count FROM jobs GROUP BY application_status"
            )
        }
        counts = {status: int(raw.get(status, 0)) for status in STATUSES}
        unknown = {key: int(value) for key, value in raw.items() if key not in counts}
        submitted_total = sum(counts[key] for key in ("applied", "interviewing", "rejected", "interviewed_rejected"))
        interview_total = counts["interviewing"] + counts["interviewed_rejected"]
        return {
            "counts": counts,
            "unknown_statuses": unknown,
            "submitted_total": submitted_total,
            "active_applications": counts["applied"],
            "interview_total": interview_total,
            "active_interviews": counts["interviewing"],
            "rejected_without_interview": counts["rejected"],
            "rejected_after_interview": counts["interviewed_rejected"],
        }
    finally:
        if owned:
            conn.close()


def _scoped_preview(
    connection: sqlite3.Connection,
    sources: list[str],
    job_ids: list[int],
    before_date: str | None,
) -> tuple[list[sqlite3.Row], str, list[object]]:
    predicates = [f"application_status IN ({','.join('?' for _ in sources)})"]
    parameters: list[object] = list(sources)
    if job_ids:
        predicates.append(f"id IN ({','.join('?' for _ in job_ids)})")
        parameters.extend(job_ids)
    if before_date:
        date.fromisoformat(before_date)
        predicates.append("date(date_discovered) < date(?)")
        parameters.append(before_date)
    where = " AND ".join(predicates)
    rows = connection.execute(
        f"SELECT id, company, role_title, application_status, date_discovered FROM jobs WHERE {where} ORDER BY id",
        parameters,
    ).fetchall()
    return rows, where, parameters


def transition_jobs(
    root: Path,
    *,
    from_statuses: Iterable[str],
    to_status: str,
    job_ids: Iterable[int] = (),
    before_date: str | None = None,
    confirmed_submission: bool = False,
    execute: bool = False,
) -> dict[str, Any]:
    sources = list(dict.fromkeys(from_statuses))
    ids = list(dict.fromkeys(int(value) for value in job_ids))
    if not sources:
        raise ValueError("at least one source status is required")
    unknown = sorted(set(sources + [to_status]) - set(STATUSES))
    if unknown:
        raise ValueError(f"unknown status: {', '.join(unknown)}")
    protected = sorted(set(sources) & PROTECTED_BULK_SOURCES)
    if protected:
        raise ValueError(f"protected bulk source status: {', '.join(protected)}")
    if to_status in {"rejected", "interviewed_rejected", "interviewing"}:
        raise ValueError("use the dedicated interview/reject command for post-submit outcomes")
    if to_status == "applied" and not confirmed_submission:
        raise ValueError("moving a job to applied requires visible submission confirmation")
    invalid = [source for source in sources if to_status not in ALLOWED_BULK_TRANSITIONS.get(source, set())]
    if invalid:
        raise ValueError(f"transition to {to_status} is not allowed from: {', '.join(invalid)}")
    if not ids and not before_date:
        raise ValueError("scope the transition with job IDs or a before date")

    path = _require_database(root)
    connection = connect(path)
    connection.isolation_level = None
    try:
        preview, _, _ = _scoped_preview(connection, sources, ids, before_date)
        result: dict[str, Any] = {
            "execute": execute,
            "from_statuses": sources,
            "to_status": to_status,
            "confirmed_submission": confirmed_submission,
            "matched_count": len(preview),
            "matched_rows": [dict(row) for row in preview],
        }
        if execute and preview:
            matched_ids = [int(row["id"]) for row in preview]
            connection.execute("BEGIN IMMEDIATE")
            try:
                cursor = connection.execute(
                    f"""
                    UPDATE jobs SET application_status = ?
                    WHERE id IN ({','.join('?' for _ in matched_ids)})
                      AND application_status IN ({','.join('?' for _ in sources)})
                    """,
                    [to_status, *matched_ids, *sources],
                )
                if cursor.rowcount != len(matched_ids):
                    raise RuntimeError("concurrent status change detected")
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
                foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
                if integrity != "ok" or foreign_keys:
                    raise RuntimeError("database integrity verification failed")
                connection.execute("COMMIT")
            except Exception:
                connection.execute("ROLLBACK")
                raise
            result.update(
                {
                    "updated_count": len(matched_ids),
                    "integrity_check": "ok",
                    "foreign_key_check_rows": 0,
                    "report": status_report(root, connection),
                }
            )
        return result
    finally:
        connection.close()


def _single_transition(root: Path, job_id: int, expected: str, target: str, execute: bool) -> dict[str, Any]:
    path = _require_database(root)
    connection = connect(path)
    connection.isolation_level = None
    try:
        row = connection.execute(
            "SELECT id, company, role_title, application_status FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"job not found: {job_id}")
        if row["application_status"] != expected:
            raise ValueError(
                f"job {job_id} must be {expected} before becoming {target}; current status is {row['application_status']}"
            )
        result: dict[str, Any] = {
            "execute": execute,
            "job": dict(row),
            "from_status": expected,
            "to_status": target,
        }
        if execute:
            connection.execute("BEGIN IMMEDIATE")
            try:
                cursor = connection.execute(
                    "UPDATE jobs SET application_status = ? WHERE id = ? AND application_status = ?",
                    (target, job_id, expected),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError("concurrent status change detected")
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
                foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
                if integrity != "ok" or foreign_keys:
                    raise RuntimeError("database integrity verification failed")
                connection.execute("COMMIT")
            except Exception:
                connection.execute("ROLLBACK")
                raise
            result["updated_job"] = dict(
                connection.execute(
                    "SELECT id, company, role_title, application_status FROM jobs WHERE id = ?", (job_id,)
                ).fetchone()
            )
            result["report"] = status_report(root, connection)
        return result
    finally:
        connection.close()


def interview_job(root: Path, job_id: int, execute: bool = False) -> dict[str, Any]:
    return _single_transition(root, job_id, "applied", "interviewing", execute)


def reject_job(root: Path, job_id: int, *, interviewed: bool = False, execute: bool = False) -> dict[str, Any]:
    if interviewed:
        return _single_transition(root, job_id, "interviewing", "interviewed_rejected", execute)
    return _single_transition(root, job_id, "applied", "rejected", execute)


def score_job(
    root: Path,
    job_id: int,
    *,
    grade: str,
    reasons: Iterable[str],
    qualifies: bool | None = None,
    execute: bool = False,
) -> dict[str, Any]:
    if grade not in GRADES:
        raise ValueError(f"unsupported grade: {grade}")
    reason_list = [reason.strip() for reason in reasons if reason.strip()]
    if not reason_list:
        raise ValueError("at least one match/gap reason is required")
    threshold = str(load_config(root).get("matching", {}).get("minimum_grade", "B-"))
    if threshold not in GRADES:
        raise ValueError(f"configured minimum grade is invalid: {threshold}")
    meets_threshold = GRADES.index(grade) <= GRADES.index(threshold)
    accepted = meets_threshold if qualifies is None else qualifies
    target = "discovered" if accepted else "skipped"
    path = _require_database(root)
    connection = connect(path)
    connection.isolation_level = None
    try:
        row = connection.execute(
            "SELECT id, company, role_title, application_status FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"job not found: {job_id}")
        if row["application_status"] != "unscored":
            raise ValueError(f"job {job_id} is {row['application_status']}; only unscored jobs may be scored")
        result: dict[str, Any] = {
            "execute": execute,
            "job": dict(row),
            "grade": grade,
            "configured_threshold": threshold,
            "meets_threshold": meets_threshold,
            "target_status": target,
            "reasons": reason_list,
        }
        if execute:
            connection.execute("BEGIN IMMEDIATE")
            try:
                cursor = connection.execute(
                    """
                    UPDATE jobs
                    SET match_score = ?, recommended_resume = 'Base', key_match_reasons = ?, application_status = ?
                    WHERE id = ? AND application_status = 'unscored'
                    """,
                    (grade, "\n".join(reason_list), target, job_id),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError("concurrent status change detected")
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
                if integrity != "ok" or connection.execute("PRAGMA foreign_key_check").fetchall():
                    raise RuntimeError("database integrity verification failed")
                connection.execute("COMMIT")
            except Exception:
                connection.execute("ROLLBACK")
                raise
            result["updated_job"] = dict(
                connection.execute(
                    "SELECT id, company, role_title, match_score, recommended_resume, application_status FROM jobs WHERE id = ?",
                    (job_id,),
                ).fetchone()
            )
        return result
    finally:
        connection.close()


def _stored_path(root: Path, value: Path) -> str:
    resolved = value.expanduser().resolve()
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return str(resolved)


def record_materials(
    root: Path,
    job_id: int,
    *,
    resume_pdf: Path,
    cover_letter_pdf: Path,
    resume_tex: Path | None = None,
    rationale: str = "",
    keyword_gaps: str = "",
    coverage_before: int | None = None,
    coverage_after: int | None = None,
    execute: bool = False,
) -> dict[str, Any]:
    resume_pdf = resume_pdf.expanduser().resolve()
    cover_letter_pdf = cover_letter_pdf.expanduser().resolve()
    for label, value in (("resume PDF", resume_pdf), ("cover-letter PDF", cover_letter_pdf)):
        if value.suffix.lower() != ".pdf" or not value.is_file():
            raise ValueError(f"{label} must be an existing PDF: {value}")
    if resume_tex is not None:
        resume_tex = resume_tex.expanduser().resolve()
        if resume_tex.suffix.lower() != ".tex" or not resume_tex.is_file():
            raise ValueError(f"tailored resume source must be existing TeX: {resume_tex}")
    path = _require_database(root)
    connection = connect(path)
    connection.isolation_level = None
    try:
        row = connection.execute(
            "SELECT id, company, role_title, application_status FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"job not found: {job_id}")
        if row["application_status"] != "discovered":
            raise ValueError(f"job {job_id} must be discovered before materials are recorded")
        result: dict[str, Any] = {
            "execute": execute,
            "job": dict(row),
            "resume_pdf": _stored_path(root, resume_pdf),
            "cover_letter_pdf": _stored_path(root, cover_letter_pdf),
            "resume_tex": _stored_path(root, resume_tex) if resume_tex else None,
            "target_status": "ready",
        }
        if execute:
            connection.execute("BEGIN IMMEDIATE")
            try:
                cursor = connection.execute(
                    """
                    UPDATE jobs
                    SET tailored_resume_path = ?, cover_letter_path = ?, application_status = 'ready'
                    WHERE id = ? AND application_status = 'discovered'
                    """,
                    (result["resume_pdf"], result["cover_letter_pdf"], job_id),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError("concurrent status change detected")
                if resume_tex:
                    connection.execute(
                        """
                        INSERT INTO tailored_resumes (
                            job_id, base_resume, tailored_resume_path, tailoring_rationale,
                            keyword_gaps_addressed, coverage_before, coverage_after, date_created
                        ) VALUES (?, 'Base', ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            job_id,
                            result["resume_tex"],
                            rationale,
                            keyword_gaps,
                            coverage_before,
                            coverage_after,
                            date.today().isoformat(),
                        ),
                    )
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
                if integrity != "ok" or connection.execute("PRAGMA foreign_key_check").fetchall():
                    raise RuntimeError("database integrity verification failed")
                connection.execute("COMMIT")
            except Exception:
                connection.execute("ROLLBACK")
                raise
            result["updated_job"] = dict(
                connection.execute(
                    "SELECT id, company, role_title, application_status, tailored_resume_path, cover_letter_path FROM jobs WHERE id = ?",
                    (job_id,),
                ).fetchone()
            )
        return result
    finally:
        connection.close()
