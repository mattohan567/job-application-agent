# Copy-Paste Job Workflow

Evaluate and track one job supplied by the candidate. This workflow takes precedence whenever "copy paste" appears in the request.

## 1. Capture

Accept a pasted description, a URL, or both. Preserve the full posting and extract company, exact title, application link, location, salary, date posted, and ATS type.

For Greenhouse, Lever, or Ashby:

```bash
job-agent fetch URL --description-file workspace/private/intake/job_UNIQUE.txt
```

Use the fetch result only when `success` and `complete` are true. Otherwise use authoritative visible text or the user's pasted description.

## 2. Duplicate and match check

Run `.schema jobs`, then check normalized link and company/title. Reuse an eligible existing row without downgrading a protected or terminal status.

Score against confirmed evidence. If below the configured threshold, explain the decisive gaps and do not insert unless the user explicitly overrides the threshold.

## 3. Insert and score

Use `job-agent jobs add`, then `job-agent jobs score`. Preview every state change before `--execute`. The canonical resume is `Base`.

## 4. Generate verified materials

Follow `documents.md`, and `resume_tailor.md` if tailoring is warranted. Use `{Company}_{RoleShort}_{JobID}` for both TeX and PDF. When both PDFs pass validation and visual inspection, record them:

```bash
job-agent jobs materials --job-id ID \
  --resume-pdf PATH --cover-letter-pdf PATH
# Review, then repeat with --execute.
```

Include `--resume-tex` and tailoring metadata when a tailored resume was created.

## 5. Optional application

If the user asked only to add/check the job, stop at `ready`. If they asked to fill or submit, continue through `application.md` and preserve the submission boundary.
