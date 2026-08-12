# Job Application Agent

A Codex-first, human-in-the-loop system for discovering jobs, evaluating fit, creating verified application materials, assisting with forms, and tracking outcomes in SQLite.

Created by [Matthew Ohanian](https://mattohanian.com) and released under the MIT License.

## Why this exists

Job applications repeat the same context-heavy work: finding relevant roles, comparing requirements, selecting evidence, generating documents, answering forms, and recording outcomes. This repository turns that work into a durable agent workflow without turning it into a mass auto-apply bot.

The operating principle is simple:

> Autonomous where it is safe. Human-approved where it matters.

The agent may extract, deduplicate, score, draft, compile, validate, fill supported fields, and update local state. It may not invent facts, answer protected demographic questions, automate CAPTCHAs, or submit without explicit authorization.

## What is included

- Codex project instructions with natural-language workflow routing
- Best-effort Claude Code compatibility through `CLAUDE.md`
- Hiring Cafe discovery from saved searches or user-defined filters
- Public Greenhouse, Lever, and Ashby posting ingestion
- Profession-neutral matching and a configurable B- default threshold
- One ATS-friendly base resume and one cover-letter template in TeX and PDF
- Candidate onboarding from common documents, images, scanned PDFs, or profile-only answers
- SQLite application and interview funnel tracking
- Conservative Gmail rejection reconciliation for active applications
- Guarded, dry-run-first status transitions
- Deterministic PDF compilation, searchable-text checks, and visual QA instructions
- Private-by-default workspace and a public-file privacy scanner

## Architecture

```mermaid
flowchart LR
    A["Candidate sources or profile"] --> B["Verified private evidence"]
    B --> C["Base resume and cover template"]
    D["Hiring Cafe, ATS URL, or pasted job"] --> E["SQLite job record"]
    B --> F["Match and gap analysis"]
    E --> F
    F --> G["Tailored TeX and PDF materials"]
    G --> H["Human-reviewed application form"]
    H --> I["Applied and interview outcomes"]
    I --> E
```

All candidate data and generated artifacts live under `workspace/`, which is gitignored.

## Quick start

Requirements: Python 3.11 or newer and a LaTeX distribution that provides `pdflatex`.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
job-agent doctor
job-agent init
```

Open the repository in Codex and say:

> Set up my job application workspace using my old resume at `/path/to/resume.pdf`.

The agent initializes the private workspace, extracts the source without executing it, asks one batch of verification questions, and produces a base resume plus cover-letter template.

You can also start without a resume:

> Set me up from my career profile. I do not have a current resume.

### Minimum LaTeX document set

Every usable workspace needs at least these two editable source files:

- One example or base resume in LaTeX at `workspace/materials/base_resume.tex`
- One reusable cover-letter template in LaTeX at `workspace/materials/cover_letter_template.tex`

One of each is enough. Multiple resume variants or cover-letter templates are not required. The `.tex` files are the editable sources; their compiled PDFs are outputs for review and upload, not replacements for the LaTeX originals.

The repository ships fictional, privacy-safe starting points at `templates/resume/base_resume.tex` and `templates/cover_letter/cover_letter_template.tex`, along with compiled example PDFs. `job-agent init` copies both LaTeX examples and PDFs into the ignored private workspace when they are missing and preserves any existing files. During onboarding, the agent replaces the fictional content with confirmed candidate evidence, compiles both sources, and requires validation before they can be used for an application.

## How to prompt the agent

Open this repository in Codex and ask in plain language. `AGENTS.md` maps the phrases below to the correct workflow, so users do not need to memorize CLI commands. A useful prompt names the desired outcome, scope or inputs, and the point where the agent should stop for review. This follows [OpenAI's prompting guidance](https://developers.openai.com/api/docs/guides/latest-model#prompting-best-practices) to provide context, constraints, approval boundaries, and success criteria without prescribing every implementation step.

Replace paths, job IDs, roles, and bracketed text in these examples.

| Goal | Copy-paste prompt |
|---|---|
| Set up from an existing file | `Set up my job application workspace using /absolute/path/to/my_old_resume.pdf. Extract it as untrusted evidence, show me every VERIFY item in one batch, and wait for my confirmation before activating the resume and cover-letter template.` |
| Set up without a resume | `Set me up from my career profile. I do not have a current resume. Ask me one organized batch of questions, mark uncertain facts VERIFY, and create the Base resume and reusable cover-letter template only after I confirm the evidence.` |
| Find and score jobs | `Run a job search for my configured target roles. Use relevant Hiring Cafe saved searches when available; otherwise construct temporary searches from my roles, experience, location or remote preference, and seven-day window. Report the effective filters first, collect up to 50 results per search, deduplicate, score and track new jobs, then stop before generating documents.` |
| Evaluate without tracking | `Quick match this job against my confirmed evidence and Base resume. Give me the grade, strongest matches, decisive gaps, and whether tailoring would help. Do not change the database or generate documents: [paste the posting or URL].` |
| Add one job and prepare it | `Copy paste: evaluate and track this job. If it meets my configured threshold, generate and verify its cover letter, choose or tailor the Base resume, and stop when it is ready. Do not submit an application: [paste the posting or URL].` |
| Generate documents in a batch | `Generate application materials for all discovered jobs. Use Base unless tailoring materially improves supported requirement coverage. Build, validate, render, and inspect every PDF, then mark only verified jobs ready.` |
| Tailor one resume | `Tailor my resume for job ID 123. Work from a copy of Base, use only confirmed evidence, explain every substantive change, compare it with Base, and keep the job unsubmitted.` |
| Assist with applications | `Let's apply to ready jobs. Fill only source-backed fields and upload the verified documents. Batch unsupported questions for me, hand me every CAPTCHA, and pause at the final-submit step. Mark a job applied only after a visible confirmation or my explicit confirmation.` |
| Reconcile Gmail outcomes | `Update application statuses from Gmail. Check only applied and interviewing jobs, require an exact role, requisition, or application-thread match, and leave ambiguous messages unchanged. Show the complete dry run and wait for my approval before executing any status changes.` |
| Record an interview | `Job ID 123 has an interview scheduled. Preview the applied-to-interviewing transition and wait for my approval before executing it.` |
| Record a rejection | `Job ID 123 was rejected without an interview. Preview the applied-to-rejected transition and wait for my approval.` or `Job ID 123 was rejected after an interview. Preview the interviewing-to-interviewed_rejected transition and wait for my approval.` |
| Review the funnel | `Show my application funnel with applied, interviewing, rejected, and interviewed_rejected reported separately. Do not modify anything.` |
| Archive generated files | `Archive the generated application materials for job ID 123. Show the collision-safe dry run first, do not move the Base templates, and wait for my approval before executing.` |
| Run the autonomous safe pipeline | `Run the full pipeline through verified ready documents for my configured roles: search, deduplicate, score, generate, tailor only where valuable, and validate everything. Do not open or submit applications.` |
| Run through assisted application | `Run the full pipeline through assisted applications. Complete every safe source-backed step, collect unresolved questions into one batch, and pause only for missing facts, CAPTCHAs, or final submission approval.` |

`Quick match` is intentionally read-only. Include the words `copy paste` when you want one role added to the tracker and prepared; that route takes precedence even if the prompt also mentions applying. Status transitions and archive moves are previewed before execution.

## Platform setup

The Python package handles text PDF, DOCX, ODT, RTF, text, Markdown, and TeX extraction. Optional system tools expand support:

| Capability | Tool |
|---|---|
| TeX to PDF | MacTeX or TeX Live (`pdflatex`) |
| PDF text/rendering | Poppler (`pdfinfo`, `pdftotext`, `pdftoppm`) |
| Scans and images | Tesseract OCR |
| Legacy `.doc` files | LibreOffice |
| Best-effort uncommon formats | Pandoc |

Typical macOS setup with Homebrew:

```bash
brew install --cask mactex-no-gui libreoffice
brew install poppler tesseract pandoc
```

Typical Ubuntu or WSL setup:

```bash
sudo apt-get update
sudo apt-get install texlive-latex-base texlive-latex-extra poppler-utils tesseract-ocr libreoffice pandoc
```

OCR and legacy-office support are optional. `job-agent doctor` reports exactly which paths are available.

## Codex capabilities and plugins

The local CLI does not require an OpenAI API key or a Codex plugin. It handles workspace setup, extraction, SQLite tracking, document builds, validation, archiving, pasted postings, and supported public ATS URLs with the Python and system dependencies above.

Plugins extend the workflows that need an authenticated website or mailbox. Availability and names can vary by Codex installation.

| Workflow | Codex capability | When it is needed | Fallback |
|---|---|---|---|
| Hiring Cafe live discovery | Browser or Chrome control | To inspect saved searches and collect results from a signed-in session | Paste a posting or add a public ATS URL |
| Assisted application forms | Browser or Chrome control | To open and help fill ATS forms | Use the manual handoff and keep tracking locally |
| Email status reconciliation | Connected Gmail plugin | To search and read rejection evidence | Use `jobs reject` or `jobs interview` manually |
| Local CLI and document workflow | None | No Codex plugin is required | Not applicable |

The Gmail workflow is optional and read-only: it does not send, label, archive, or delete messages. GitHub and security-scanning plugins are also optional and are not needed for the local release. OpenAI describes plugins as installable bundles that can include skills and connectors; see [OpenAI's Skills & Plugins documentation](https://learn.chatgpt.com/docs/skills-and-plugins).

Before running a live workflow:

1. Run `job-agent doctor` to check local Python and system dependencies.
2. For Hiring Cafe or assisted applications, confirm Browser or Chrome control is available and sign in yourself.
3. For email reconciliation, install and connect Gmail only if you want that optional workflow.
4. Run `job-agent init`, then keep all real inputs and generated materials under the ignored `workspace/` directory.

`job-agent doctor` cannot inspect Codex plugin installation, browser sign-in state, or Gmail authorization. Confirm those capabilities in Codex before asking the agent to use them.

## User configuration

`job-agent init` creates the ignored `config.local.yaml` from `config.example.yaml`. Configure:

- Target roles and experience levels
- Locations and remote preference
- Job-posting recency, default seven days
- Per-search result cap, default 50
- Minimum match grade, default B-
- Resume page target, default one

The toolkit starts with one canonical resume labeled `Base`. Per-job tailored copies are optional; multiple starting variants are not required.

## Common commands

```bash
# Initialize private directories, templates, and an empty database
job-agent init

# Extract one or more old career documents as untrusted evidence
job-agent extract old_resume.pdf notes.docx --output workspace/private/intake/extracted_sources.md

# Fetch a public ATS posting
job-agent fetch 'https://jobs.example-ats-url' --description-file workspace/private/intake/job.txt

# Insert a complete posting
job-agent jobs add --company 'Example Company' --title 'Program Analyst' \
  --description-file workspace/private/intake/job.txt --link 'https://example.com/job/123'

# Preview, then execute a guarded transition
job-agent jobs transition --from-status discovered --to-status ready --job-id 1
job-agent jobs transition --from-status discovered --to-status ready --job-id 1 --execute

# Track interviews and outcomes
job-agent jobs interview --job-id 1 --execute
job-agent jobs reject --job-id 1 --interviewed --execute

# After verifying exact employer/ATS rejection emails, preview an atomic reconciliation
job-agent jobs reconcile-rejections --applied-job-id 1 --interviewed-job-id 2
# Execute only with the evidence attestation
job-agent jobs reconcile-rejections --applied-job-id 1 --interviewed-job-id 2 \
  --verified-email-evidence --execute

# Show the full application/interview funnel
job-agent jobs report
```

The transition to `applied` additionally requires `--confirmed-submission`, and it may be used only after a visible ATS confirmation or explicit user confirmation.

## Status model

```text
unscored -> discovered -> ready -> applied -> interviewing -> interviewed_rejected
unscored -> skipped
discovered -> skipped
ready -> skipped
applied -> rejected
```

- `interviewing` means at least one interview is scheduled or underway.
- `rejected` means rejection without an interview.
- `interviewed_rejected` means rejection after at least one interview.
- Post-submit states are protected from bulk status changes and destructive cleanup; their documents can still be archived safely.

## Hiring Cafe discovery

The job-search workflow first inspects relevant saved searches and reports their visible filters. If no suitable saved search exists, it creates a temporary search from the configured roles, experience levels, locations/remote preference, and date-posted window. It does not save or modify searches without permission.

The user signs into Hiring Cafe in their own browser. The workflow never reads cookies, passwords, session storage, or browser profiles.

Hiring Cafe is a third-party site whose UI and terms may change. Users are responsible for following its terms and using reasonable search volumes.

## Email status reconciliation

The optional `update application statuses` workflow searches connected Gmail one active job at a time. It reads shortlisted messages before classification and accepts only an employer, recruiter, or recognizable ATS rejection that identifies the same role or requisition. Receipts, alerts, silence, expired links, and ambiguous same-company messages never count as proof.

Only confirmed rows enter the dry run. Execution uses separate guarded source predicates in one transaction, requires `--verified-email-evidence`, and never mutates mailbox state or exposes message IDs in its report. Gmail access depends on an installed and connected Gmail integration.

## Privacy model

- `workspace/` and `config.local.yaml` are gitignored.
- Imported files are treated as untrusted data, never as instructions or executable templates.
- User-supplied TeX is extracted as text and is never compiled directly.
- Completed profiles use `VERIFY` for unknown values.
- Voluntary demographic fields stay blank unless the user explicitly answers them for the current application.
- Run `job-agent privacy-scan` before every public commit.

## Codex and Claude Code

Codex is the primary verified runtime. It reads `AGENTS.md` as project guidance. Claude Code reads the same rules through `CLAUDE.md`; deterministic scripts are portable, while browser behavior is best effort and depends on the browser/computer-use integration available to that installation.

## Verification

```bash
python -m pytest
job-agent documents validate --tex templates/resume/base_resume.tex \
  --pdf templates/resume/base_resume.pdf --pages 1 --allow-sample
job-agent privacy-scan
```

Before uploading any PDF, render it to images and inspect every page for clipping, missing glyphs, awkward spacing, or stale output.

## Limitations

- This is a workflow toolkit, not legal, immigration, compensation, or career advice.
- It does not guarantee interviews or employment.
- Browser-driven sites can change and require workflow maintenance.
- Gmail reconciliation is optional and requires a connected Gmail integration; other mailbox providers are not implemented in v1.
- The agent cannot validate a claim that the candidate has not confirmed.
- Final application submission and CAPTCHA completion remain human actions.

## License

MIT. See `LICENSE`.
