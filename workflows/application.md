# Assisted Job Application Workflow

Open and fill `ready` applications while preserving human control over unsupported answers, CAPTCHAs, attestations, and submission.

## 1. Query ready jobs

Run `.schema jobs`, then select only `ready` jobs. Resolve and verify the exact resume and cover-letter PDFs. Never apply to `applied`, `interviewing`, `skipped`, `rejected`, or `interviewed_rejected` jobs.

Partition selected jobs into eligible preflight candidates and ATS-policy holds. If a normalized `ats_type` appears in `application.excluded_ats`, do not open or fill it unless the user explicitly overrides the policy for that named job. Report it and leave it `ready`.

## 2. Choose application mode

- **Assisted ATS:** use an available authenticated browser integration and keep one tab per selected application.
- **Manual handoff:** open/provide the normalized link and exact document paths when browser automation is unavailable and the form has already been verified as short, or when the user explicitly overrides the policy for that named job.

Never inspect browser credential/session storage.

Before entering candidate data or uploading documents, preflight the live form. Under `short_only`, it is eligible only when it has one primary data-entry page, requires no account creation, does not require manual resume, employment, or education re-entry, and has no lengthy questionnaire or assessment. Review and confirmation pages are allowed. ATS type alone never proves eligibility.

If the form is long or cannot be classified safely, stop before filling or uploading, close the intermediate tab unless it is needed for review, leave the job `ready`, report the exact reason, and continue with eligible jobs. Proceed only after an explicit named-job override.

## 3. Fill in two passes

First pass:

- Fill identity, contact, employment, education, and other source-backed fields.
- Upload the verified PDFs.
- Leave optional unsupported fields blank.
- Record unsupported required narrative questions in `Pending Questions`.

Second pass:

- Ask all pending questions in one numbered batch.
- Save reusable confirmed facts in the appropriate private profile.
- Refill matching open forms and verify the populated answers.

Salary choices, legal attestations, conflict disclosures, and company-specific consent require current user direction and are not reusable defaults unless explicitly designated.

## 4. Human-only boundaries

- Hand every CAPTCHA to the user; do not solve or bypass it.
- Leave voluntary demographic answers blank unless explicitly supplied for that application.
- Reconfirm every remaining `VERIFY` value.
- At the final-submit step, show the completed state and ask for explicit authorization unless the original request explicitly and unambiguously authorized submission.

## 5. Verify submission

A button click is not proof. Require a visible ATS success/confirmation page or explicit user confirmation.

After verification, preview and execute:

```bash
job-agent jobs transition --from-status ready --to-status applied --job-id ID --confirmed-submission
job-agent jobs transition --from-status ready --to-status applied --job-id ID --confirmed-submission --execute
```

Then archive only the verified job's generated materials. Report fields filled, documents attached, unanswered fields, policy-held jobs and confirmation that they remain `ready`, submission evidence, status, and archive results.

## 6. Interview and rejection follow-up

When an interview is scheduled or underway:

```bash
job-agent jobs interview --job-id ID
job-agent jobs interview --job-id ID --execute
```

If rejected without an interview, use `job-agent jobs reject`. If rejected after at least one interview, the job must first be `interviewing`, then use `job-agent jobs reject --interviewed`. Both rejection outcomes are terminal.

For routine reconciliation of multiple active applications against Gmail rejection messages, follow `update_application_statuses.md` instead of searching or updating rows ad hoc.
