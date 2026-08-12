# Archive Application Materials Workflow

Move generated TeX/PDF pairs out of upload-facing directories without changing database paths. Base templates are never archived.

## 1. Dry run

Run `.schema jobs`, then preview exact operations:

```bash
job-agent archive --status applied --job-id ID
```

Allowed archive-recovery statuses are `applied`, `interviewing`, `skipped`, `rejected`, and `interviewed_rejected`. Post-submit materials should normally have been archived when the application became `applied`; later statuses are supported for recovery.

Review every source and destination. Do not use `--all-generated` when a precise job scope is available.

## 2. Execute and verify

Repeat with `--execute`. Resolve filename collisions with a timestamp rather than overwriting an existing archive. Verify files moved, base files remained, database integrity passes, and DB-referenced files can be resolved by basename in the archive.

Report moved files and any missing or ignored path.
