# Full Job Pipeline

Run the component workflows in this order:

1. `onboarding.md` if private profiles or base materials are missing/unconfirmed.
2. `job_search.md` for saved-search or constructed Hiring Cafe discovery.
3. `documents.md`, including `resume_tailor.md` only where it adds value.
4. `application.md` only when the user asked to fill/apply.
5. `archive.md` after verified application outcomes.

Completion requires:

- Every new job has a full description, score, and non-`unscored` status.
- Every `ready` job has verified uploadable PDFs.
- No job is marked `applied` without visible confirmation.
- Interview transitions use the dedicated single-job commands.
- All mutations pass integrity checks.
- No private workspace material is tracked by Git.
