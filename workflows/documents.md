# Application Document Workflow

Generate job-specific cover letters and select or tailor the single `Base` resume for `discovered` jobs.

## 1. Select eligible jobs

Run `.schema jobs`, then query only `discovered` jobs. Exclude `applied`, `interviewing`, `skipped`, `rejected`, and `interviewed_rejected` from document generation.

Confirm the full description, match grade, reasons, and artifact key for each selected job.

## 2. Build the cover letter

Copy the private cover-letter template to:

```text
workspace/generated/cover_letters/active/cover_letter_{ArtifactKey}.tex
```

Customize:

- Greeting and exact role
- A specific, supportable company/team connection
- Two or three evidence blocks mapped to the posting
- Closing tied to the role
- Relevant keywords that are already supported by evidence

Keep the letter direct, profession-appropriate, one page, and approximately 250-400 words. Do not repeat the resume or manufacture enthusiasm, metrics, skills, or domain experience.

Build to the same-stem PDF with `job-agent documents build`.

## 3. Select or tailor the resume

Use the base resume PDF when it already presents the strongest evidence. If tailoring materially improves requirement coverage, follow `resume_tailor.md` and create a job-specific TeX/PDF pair under `workspace/generated/resumes/active/`.

## 4. Validate

Run `job-agent documents validate` for every generated document with `career_evidence.md` as evidence. Then render each PDF and inspect every page.

Fail the document if it has:

- Unsupported claims, metrics, or domain language
- `VERIFY` or unresolved template tokens
- More pages than configured
- Missing/search-inaccessible text
- Clipping, overlap, tiny type, missing glyphs, or excessive empty space
- A stale or ambiguously named PDF

## 5. Mark ready

Preview and then execute `job-agent jobs materials` with the exact selected resume PDF and generated cover-letter PDF. Include tailored-resume TeX and rationale when applicable.

Report the job ID, exact paths, tailoring decision, validation results, and final status.
