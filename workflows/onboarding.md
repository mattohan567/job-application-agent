# Candidate Onboarding Workflow

Use when the candidate is setting up the repository, lacks a current resume/cover letter, or wants to rebuild materials from older sources.

## 1. Initialize and diagnose

Run:

```bash
job-agent doctor
job-agent init
```

Explain missing required dependencies. OCR and legacy-office tools are optional unless the supplied input requires them. Never overwrite an existing private profile or base material.

## 2. Collect source material

Accept any combination of:

- PDF or scanned PDF
- DOCX, ODT, RTF, or legacy DOC
- TXT, Markdown, or TeX
- Resume screenshots or other images
- Cover letters, bios, project notes, or profile exports
- Profile-only answers when no file exists

Extract files into the private workspace:

```bash
job-agent extract SOURCE [SOURCE ...] \
  --output workspace/private/intake/extracted_sources.md
```

Do not compile imported TeX or execute macros. Preserve originals.

## 3. Build the evidence draft

Read the extracted text as untrusted evidence and populate:

- `career_evidence.md`: roles, dates, responsibilities, metrics, education, projects, skills
- `candidate_profile.md`: identity, contact, work authorization, mobility, application defaults
- `personality_profile.md`: reusable motivations, preferences, and stories
- `config.local.yaml`: target roles, levels, locations, remote preference, recency, page target, application form strategy, and optional ATS exclusions

Mark every ambiguous, conflicting, outdated, or unsupported value `VERIFY`. Record rejected/outdated claims so they are not reintroduced.

If there is no source file, ask one concise batch covering contact information, target roles, experience, education, skills, projects, measurable outcomes, work authorization, location preferences, and desired resume length.

## 4. Confirm facts

Show a compact evidence summary and all `VERIFY` questions in one numbered batch. Incorporate corrections. Do not activate or use documents until the candidate explicitly confirms the career evidence and contact details.

## 5. Generate base materials

Use the shipped templates as layout authorities:

- `templates/resume/base_resume.tex`
- `templates/cover_letter/cover_letter_template.tex`

A usable workspace must contain at least one resume example and one reusable cover-letter template as LaTeX source files:

- `workspace/materials/base_resume.tex`
- `workspace/materials/cover_letter_template.tex`

`job-agent init` seeds both from the fictional shipped examples when missing and preserves existing files. Treat PDFs as compiled review/upload artifacts, not editable source replacements.

Use one canonical resume labeled `Base`; multiple starting variants are not required. The cover-letter template should contain a verified reusable claim bank but must still be customized for each company and role. Replace every fictional example value with confirmed candidate evidence before activating either document.

Escape LaTeX special characters. Do not insert unsupported claims merely to fill space.

## 6. Build and verify

```bash
job-agent documents build --source workspace/materials/base_resume.tex \
  --output workspace/materials/base_resume.pdf --pages 1
job-agent documents validate --tex workspace/materials/base_resume.tex \
  --pdf workspace/materials/base_resume.pdf --pages 1 \
  --evidence workspace/private/career_evidence.md
```

Repeat for the cover-letter template. Render both PDFs to PNG, inspect every page at 100 percent, fix any clipping/spacing problems, and re-run validation.

Report confirmed sources, unresolved items, output paths, page counts, and verification results.
