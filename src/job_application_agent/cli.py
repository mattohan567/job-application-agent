from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from .archive import ARCHIVABLE_STATUSES, archive_materials
from .ats import fetch_posting
from .config import ensure_local_config, resolve_root, workspace_path
from .db import (
    GRADES,
    STATUSES,
    add_job,
    init_database,
    interview_job,
    reconcile_rejections,
    record_materials,
    reject_job,
    score_job,
    status_report,
    transition_jobs,
)
from .documents import build_pdf, validate_pdf
from .extract import extract_sources
from .privacy import privacy_scan


def _print(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def _rooted(root: Path, value: Path | None) -> Path | None:
    if value is None:
        return None
    expanded = value.expanduser()
    return expanded.resolve() if expanded.is_absolute() else (root / expanded).resolve()


def doctor() -> dict[str, Any]:
    python_modules = ("pypdf", "docx", "odf", "striprtf", "PIL", "yaml")
    commands = {
        "required": ("pdflatex",),
        "recommended": ("pdfinfo", "pdftotext", "pdftoppm"),
        "optional_ocr": ("tesseract",),
        "optional_office": ("soffice", "pandoc"),
    }
    module_status = {name: importlib.util.find_spec(name) is not None for name in python_modules}
    command_status = {
        group: {name: shutil.which(name) or "" for name in names}
        for group, names in commands.items()
    }
    missing_required = [name for name, present in module_status.items() if not present]
    missing_required.extend(name for name, path in command_status["required"].items() if not path)
    return {
        "ok": not missing_required,
        "python": sys.version.split()[0],
        "python_modules": module_status,
        "commands": command_status,
        "missing_required": missing_required,
    }


def init_workspace(root: Path) -> dict[str, Any]:
    config_path = ensure_local_config(root)
    workspace = workspace_path(root)
    directories = (
        workspace / "private/intake",
        workspace / "materials",
        workspace / "generated/resumes/active",
        workspace / "generated/cover_letters/active",
        workspace / "archive/resumes",
        workspace / "archive/cover_letters",
    )
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
    copies = {
        root / "templates/profiles/candidate_profile.example.md": workspace / "private/candidate_profile.md",
        root / "templates/profiles/career_evidence.example.md": workspace / "private/career_evidence.md",
        root / "templates/profiles/personality_profile.example.md": workspace / "private/personality_profile.md",
        root / "templates/resume/base_resume.tex": workspace / "materials/base_resume.tex",
        root / "templates/resume/base_resume.pdf": workspace / "materials/base_resume.pdf",
        root / "templates/cover_letter/cover_letter_template.tex": workspace / "materials/cover_letter_template.tex",
        root / "templates/cover_letter/cover_letter_template.pdf": workspace / "materials/cover_letter_template.pdf",
    }
    created: list[str] = []
    preserved: list[str] = []
    for source, destination in copies.items():
        if destination.exists():
            preserved.append(str(destination))
            continue
        if not source.is_file():
            raise FileNotFoundError(f"shipped template is missing: {source}")
        shutil.copyfile(source, destination)
        created.append(str(destination))
    keywords = workspace / "private/missing_keywords.md"
    if not keywords.exists():
        keywords.write_text("# Missing Keywords\n\nConfirmed gaps discovered during matching are recorded here.\n", encoding="utf-8")
        created.append(str(keywords))
    database = init_database(root)
    return {
        "root": str(root),
        "workspace": str(workspace),
        "config": str(config_path),
        "created": created,
        "preserved": preserved,
        "database": database,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="job-agent", description="Deterministic tooling for job-application agent workflows")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root (default: current directory)")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("doctor", help="Check Python and document-tool dependencies")
    commands.add_parser("init", help="Create the ignored user workspace and empty database")

    extract = commands.add_parser("extract", help="Extract untrusted candidate source files to Markdown")
    extract.add_argument("sources", nargs="+", type=Path)
    extract.add_argument("--output", type=Path, default=Path("workspace/private/intake/extracted_sources.md"))

    fetch = commands.add_parser("fetch", help="Fetch a public Greenhouse, Lever, or Ashby posting")
    fetch.add_argument("url")
    fetch.add_argument("--description-file", type=Path)

    jobs = commands.add_parser("jobs", help="Manage job records and guarded statuses")
    job_commands = jobs.add_subparsers(dest="jobs_command", required=True)
    add = job_commands.add_parser("add", help="Insert one full job posting")
    add.add_argument("--company", required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--description-file", required=True, type=Path)
    add.add_argument("--link", default="")
    add.add_argument("--date-posted", default="")
    add.add_argument("--location", default="")
    add.add_argument("--salary", default="")
    add.add_argument("--ats", default="unknown")

    transition = job_commands.add_parser("transition", help="Preview or execute a guarded bulk transition")
    transition.add_argument("--from-status", action="append", required=True, choices=STATUSES, dest="from_statuses")
    transition.add_argument("--to-status", required=True, choices=STATUSES)
    transition.add_argument("--job-id", action="append", type=int, default=[], dest="job_ids")
    transition.add_argument("--before-date")
    transition.add_argument(
        "--confirmed-submission",
        action="store_true",
        help="Required when moving ready jobs to applied; use only after visible submission confirmation",
    )
    transition.add_argument("--execute", action="store_true")

    score = job_commands.add_parser("score", help="Record a grounded match grade for one unscored job")
    score.add_argument("--job-id", required=True, type=int)
    score.add_argument("--grade", required=True, choices=GRADES)
    score.add_argument("--reason", action="append", required=True, dest="reasons")
    decision = score.add_mutually_exclusive_group()
    decision.add_argument("--qualifies", action="store_true")
    decision.add_argument("--skip", action="store_false", dest="qualifies")
    score.set_defaults(qualifies=None)
    score.add_argument("--execute", action="store_true")

    materials = job_commands.add_parser("materials", help="Record verified PDFs and move one discovered job to ready")
    materials.add_argument("--job-id", required=True, type=int)
    materials.add_argument("--resume-pdf", required=True, type=Path)
    materials.add_argument("--cover-letter-pdf", required=True, type=Path)
    materials.add_argument("--resume-tex", type=Path)
    materials.add_argument("--rationale", default="")
    materials.add_argument("--keyword-gaps", default="")
    materials.add_argument("--coverage-before", type=int)
    materials.add_argument("--coverage-after", type=int)
    materials.add_argument("--execute", action="store_true")

    interview = job_commands.add_parser("interview", help="Move one applied job into active interviewing")
    interview.add_argument("--job-id", required=True, type=int)
    interview.add_argument("--execute", action="store_true")

    reject = job_commands.add_parser("reject", help="Record a post-application rejection")
    reject.add_argument("--job-id", required=True, type=int)
    reject.add_argument("--interviewed", action="store_true", help="Require interviewing and use interviewed_rejected")
    reject.add_argument("--execute", action="store_true")

    reconcile = job_commands.add_parser(
        "reconcile-rejections",
        help="Atomically reconcile email-confirmed rejection outcomes",
    )
    reconcile.add_argument("--applied-job-id", action="append", type=int, default=[], dest="applied_job_ids")
    reconcile.add_argument(
        "--interviewed-job-id",
        action="append",
        type=int,
        default=[],
        dest="interviewed_job_ids",
    )
    reconcile.add_argument(
        "--verified-email-evidence",
        action="store_true",
        help="Attest that every listed job has a matching employer or ATS rejection email",
    )
    reconcile.add_argument("--execute", action="store_true")
    job_commands.add_parser("report", help="Show the full application/interview funnel")

    documents = commands.add_parser("documents", help="Build and validate TeX/PDF application materials")
    doc_commands = documents.add_subparsers(dest="documents_command", required=True)
    build = doc_commands.add_parser("build")
    build.add_argument("--source", required=True, type=Path)
    build.add_argument("--output", required=True, type=Path)
    build.add_argument("--pages", type=int, default=1)
    validate = doc_commands.add_parser("validate")
    validate.add_argument("--tex", required=True, type=Path)
    validate.add_argument("--pdf", required=True, type=Path)
    validate.add_argument("--pages", type=int, default=1)
    validate.add_argument("--evidence", action="append", type=Path, default=[])
    validate.add_argument("--require", action="append", default=[])
    validate.add_argument("--allow-sample", action="store_true")

    archive = commands.add_parser("archive", help="Preview or move generated materials into archives")
    archive.add_argument("--status", action="append", choices=sorted(ARCHIVABLE_STATUSES), dest="statuses")
    archive.add_argument("--job-id", action="append", type=int, default=[], dest="job_ids")
    archive.add_argument("--all-generated", action="store_true")
    archive.add_argument("--execute", action="store_true")

    commands.add_parser("privacy-scan", help="Fail on likely private data or secrets in public files")
    return parser


def run(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    root = resolve_root(args.root)
    if args.command == "doctor":
        result = doctor()
        return result, 0 if result["ok"] else 1
    if args.command == "init":
        return init_workspace(root), 0
    if args.command == "extract":
        output = _rooted(root, args.output)
        sources = [_rooted(root, source) for source in args.sources]
        return extract_sources(sources, output), 0
    if args.command == "fetch":
        result = fetch_posting(args.url)
        if args.description_file and result.get("description"):
            output = args.description_file if args.description_file.is_absolute() else root / args.description_file
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(str(result["description"]).strip() + "\n", encoding="utf-8")
            result["description_file"] = str(output.resolve())
        return result, 0 if result.get("success") else 1
    if args.command == "jobs":
        if args.jobs_command == "add":
            description_path = _rooted(root, args.description_file)
            return add_job(
                root,
                company=args.company,
                role_title=args.title,
                description=description_path.read_text(encoding="utf-8"),
                link=args.link,
                date_posted=args.date_posted,
                location=args.location,
                salary=args.salary,
                ats_type=args.ats,
            ), 0
        if args.jobs_command == "transition":
            return transition_jobs(
                root,
                from_statuses=args.from_statuses,
                to_status=args.to_status,
                job_ids=args.job_ids,
                before_date=args.before_date,
                confirmed_submission=args.confirmed_submission,
                execute=args.execute,
            ), 0
        if args.jobs_command == "score":
            return score_job(
                root,
                args.job_id,
                grade=args.grade,
                reasons=args.reasons,
                qualifies=args.qualifies,
                execute=args.execute,
            ), 0
        if args.jobs_command == "materials":
            return record_materials(
                root,
                args.job_id,
                resume_pdf=_rooted(root, args.resume_pdf),
                cover_letter_pdf=_rooted(root, args.cover_letter_pdf),
                resume_tex=_rooted(root, args.resume_tex),
                rationale=args.rationale,
                keyword_gaps=args.keyword_gaps,
                coverage_before=args.coverage_before,
                coverage_after=args.coverage_after,
                execute=args.execute,
            ), 0
        if args.jobs_command == "interview":
            return interview_job(root, args.job_id, args.execute), 0
        if args.jobs_command == "reject":
            return reject_job(root, args.job_id, interviewed=args.interviewed, execute=args.execute), 0
        if args.jobs_command == "reconcile-rejections":
            return reconcile_rejections(
                root,
                applied_job_ids=args.applied_job_ids,
                interviewed_job_ids=args.interviewed_job_ids,
                verified_email_evidence=args.verified_email_evidence,
                execute=args.execute,
            ), 0
        return status_report(root), 0
    if args.command == "documents":
        if args.documents_command == "build":
            return build_pdf(_rooted(root, args.source), _rooted(root, args.output), args.pages), 0
        result = validate_pdf(
            _rooted(root, args.tex),
            _rooted(root, args.pdf),
            expected_pages=args.pages,
            evidence_paths=[_rooted(root, path) for path in args.evidence],
            required_text=args.require,
            allow_sample=args.allow_sample,
        )
        return result, 0 if not result["errors"] else 1
    if args.command == "archive":
        return archive_materials(
            root,
            statuses=args.statuses or ("applied", "skipped"),
            job_ids=args.job_ids,
            all_generated=args.all_generated,
            execute=args.execute,
        ), 0
    result = privacy_scan(root)
    return result, 0 if result["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result, code = run(args)
    except (FileNotFoundError, ValueError, RuntimeError) as error:
        _print({"ok": False, "error": str(error), "error_type": type(error).__name__})
        return 1
    _print(result)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
