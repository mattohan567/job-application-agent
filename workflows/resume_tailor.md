# Resume Tailoring Workflow

Tailor only an eligible job-specific copy of the single read-only base resume.

## Eligibility

- Allowed: `unscored`, `discovered`, or `ready` when the application has not been submitted.
- Disallowed: `applied`, `interviewing`, `skipped`, `rejected`, `interviewed_rejected`.

Run `.schema jobs` and confirm eligibility before editing.

## 1. Requirement mapping

Map every important requirement to:

- Direct confirmed evidence
- Transferable/partial evidence
- Unsupported gap

Classify missing terms as safe wording alignment, supported-but-omitted evidence, or unsupported experience. Never add the third category.

## 2. Choose a tier

- **No tailor:** the base already presents the right evidence and structure.
- **Light tailor:** update summary, wording, ordering, and skills without changing underlying claims.
- **Full tailor:** restructure sections and select different confirmed bullets/projects when the role warrants it.

Do not tailor solely to chase a keyword count.

## 3. Generate safely

Copy `workspace/materials/base_resume.tex` to a unique file:

```text
workspace/generated/resumes/active/resume_{ArtifactKey}.tex
```

Keep dates, employers, titles, metrics, credentials, and domain claims consistent with confirmed evidence. Use the job's terminology only when it describes the same supported concept.

## 4. Critique and verify

Review every changed line for factual support, clarity, repetition, artificial wording, excessive keyword density, and readability. Compare the tailored version with the base and explain each substantive change.

Build, validate, render, and visually inspect the PDF. For batches of two or more, cross-check every changed bullet and skill against career evidence before presenting any result.

Record tailored-resume TeX in `tailored_resumes` and the selected uploadable PDF in `jobs` through `job-agent jobs materials`.
