# Update Application Statuses Workflow

Use when the user says "update application statuses", "check application statuses", "reconcile application rejections", or asks to check active applications against Gmail rejection messages.

This workflow reads Gmail evidence and permits only:

```text
applied      -> rejected
interviewing -> interviewed_rejected
```

Invoking the workflow authorizes those transitions only for rows supported by a verified matching rejection email. It does not authorize any Gmail mutation or any other database transition.

## 1. Load required context

Read `shared_rules.md` and the installed Gmail skill. Run `.schema jobs`, then query only the active candidate set:

```sql
SELECT id, company, role_title, link, ats_type, date_discovered, application_status
FROM jobs
WHERE application_status IN ('applied', 'interviewing')
ORDER BY date(date_discovered), id;
```

Do not routinely rescan any other status. Do not modify messages, labels, drafts, or mailbox state.

## 2. Search one exact job at a time

Use the connected Gmail search operation for summaries and message identifiers. Start with the company, exact role title, common rejection language, and a date bound beginning one day before `date_discovered`.

Example query shape:

```text
in:anywhere after:YYYY/MM/DD "Company" "Exact Role Title" ("not moving forward" OR "other candidates" OR "position filled")
```

If that misses, retry with the employer plus distinctive title tokens or a requisition ID taken from the job link, application receipt, or ATS message. Follow pagination when relevant. Shortlist plausible messages, then read their bodies. Read the thread only when surrounding context is needed to identify the role or decision.

Gmail search is discovery, not proof. Never attach a company-level rejection to a row without a role, requisition, or unambiguous application-thread match.

## 3. Classify evidence

A rejection is `confirmed` only when all are true:

- Sender is the employer, the role's recruiter, or a recognizable ATS used by the employer.
- The message identifies the same role through an exact/equivalent title, requisition ID, or unambiguous application thread.
- It explicitly says the candidacy will not advance, another candidate was selected, or the role was filled, closed, or cancelled.
- Its chronology is consistent with the application; absent a matching receipt or recruiter thread, require it to be after discovery.

Receipts, acknowledgements, alerts, newsletters, aggregator messages, silence, expired postings, inaccessible links, and ambiguous same-company messages are insufficient.

Internally record job ID, current status, email date, sender category, role/requisition match, rejection evidence, and one decision: `confirmed`, `ambiguous`, or `not found`. Only confirmed rows advance. Do not store email bodies or message IDs in the database.

## 4. Preview exact transitions

Create two explicit job-ID groups:

- `applied_job_ids`: confirmed rows currently in `applied`
- `interviewed_job_ids`: confirmed rows currently in `interviewing`

Preview them atomically:

```bash
job-agent jobs reconcile-rejections \
  --applied-job-id APPLIED_ID \
  --interviewed-job-id INTERVIEWED_ID
```

Repeat each flag for additional IDs and omit a flag when its group is empty. The command rejects missing rows, status mismatches, duplicate cross-group IDs, and empty selections. Confirm the preview exactly matches the evidence table.

## 5. Execute and verify

Only after the preview matches, repeat with:

```bash
job-agent jobs reconcile-rejections \
  --applied-job-id APPLIED_ID \
  --interviewed-job-id INTERVIEWED_ID \
  --verified-email-evidence \
  --execute
```

The command reacquires both exact source sets under `BEGIN IMMEDIATE`, applies separate guarded updates, checks both affected-row counts, verifies SQLite integrity and foreign keys, and commits only if every check passes. Any mismatch rolls back the entire reconciliation.

## 6. Report safely

Report:

- Jobs changed from `applied` to `rejected`
- Jobs changed from `interviewing` to `interviewed_rejected`
- Ambiguous or unmatched active jobs left unchanged, with concise reasons
- Updated status totals and database integrity

Identify email evidence only by employer, role, sender category, and message date. Never expose Gmail message IDs or email bodies.
