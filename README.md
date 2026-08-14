# Job Application Agent

A Codex-first, human-in-the-loop system for discovering jobs, evaluating fit, creating verified application materials, assisting with forms, and tracking outcomes in SQLite.

Created by [Matthew Ohanian](https://mattohanian.com) and released under the MIT License.

## Why this exists

Job applications repeat the same context-heavy work: finding relevant roles, comparing requirements, selecting evidence, generating documents, answering forms, and recording outcomes. This repository turns that work into a durable agent workflow without turning it into a mass auto-apply bot.

The operating principle is simple:

> Autonomous where it is safe. Human-approved where it matters.

The agent may extract, deduplicate, score, draft, compile, validate, fill supported fields, and update local state. It may not invent facts, answer protected demographic questions, automate CAPTCHAs, or submit without explicit authorization.

## Author results: one real-world snapshot

I built this workflow for my own post-graduation job search. From March 11 through August 12, 2026, it tracked 710 roles: I submitted 491 applications and intentionally skipped 219 roles after screening or review. Fourteen applications reached an interview. At this snapshot, two were still interviewing, 12 were rejected after an interview, 100 were rejected before a recorded interview, and 377 remained applied with no later outcome recorded.

These are my personal historical results, not a product benchmark or a promise of similar outcomes. I am including them to show the scale and shape of the workflow it was built to manage.

![Sankey diagram of Matthew Ohanian's 710 tracked roles: 491 applied and 219 skipped, with 14 reaching an interview and the latest statuses showing 377 still applied, 100 rejected, two still interviewing, and 12 rejected after an interview.](docs/images/author-job-application-lifecycle.png)

The lifecycle view follows each tracked role from its initial decision to its latest recorded status. A role is counted as `skipped` when it was screened below the configured threshold or intentionally passed over before submission.

![Stacked bar chart of Matthew Ohanian's 491 submitted applications across AI Engineering, Data Science, ML Engineering, and broad ML or data-science resume tracks, divided by latest outcome.](docs/images/author-applications-by-resume-track.png)

The second chart groups my historical submissions by the role-oriented resume track used at the time. Users of this repository do not need four starting resumes: the public workflow uses one canonical resume labeled `Base` and creates optional job-specific tailored copies only when they add value.

![Small-multiple bar charts of Matthew Ohanian's match-grade distribution across all 710 tracked roles and the August 12 application outcomes.](docs/images/author-match-score-distribution.png)

The third chart compares match grades overall and across each recorded outcome using the same August 12 snapshot. `Interviewed` combines the two roles still interviewing and the 12 rejected after an interview, so it intentionally overlaps those two panels.

## What is included

- Codex project instructions with natural-language workflow routing
- Best-effort Claude Code compatibility through `CLAUDE.md`
- Hiring Cafe discovery from saved searches or user-defined filters
- Short-form application filtering with a live preflight before data entry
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

Private candidate data and generated application artifacts live under `workspace/`, which is gitignored. The aggregate author results above are intentionally public.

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

## First-time setup checklist

Complete these steps once before running the full pipeline:

1. Install Python, LaTeX, and the other platform tools needed for your input formats. Run `job-agent doctor` and resolve every required dependency it reports.
2. Run `job-agent init`. This creates the gitignored private workspace, local configuration, empty SQLite database, candidate-profile drafts, and starter document files without overwriting existing material.
3. Provide an older resume, profile export, career documents, or a conversational career profile. Review every `VERIFY` item and confirm the extracted evidence before the agent activates any candidate material.
4. Keep at least one confirmed resume and one reusable cover-letter template as editable LaTeX sources. The shipped fictional examples provide the initial layout; the detailed minimum is listed below.
5. Configure target roles, experience levels, locations, remote preference, posting recency, result limit, match threshold, document page targets, form strategy, and optional ATS exclusions in `config.local.yaml`. The default is `application.form_strategy: short_only`; `application.excluded_ats` is empty and may contain normalized values such as `workday` when the user wants an ATS-specific exclusion.
6. Prepare Hiring Cafe for live discovery. Enable Browser or Chrome control in Codex, sign into Hiring Cafe yourself, and optionally create one or more saved searches covering the roles, experience levels, locations or remote preference, date window, and **Apply Process → Simple Application Forms**. Saved searches remain in the Hiring Cafe account and are never copied into the repository. If none are available, or a saved search lacks the required Simple filter under `short_only`, the agent constructs an equivalent unsaved temporary search from `config.local.yaml`. It never creates or changes a saved search without explicit permission.
7. Connect optional capabilities only for the workflows you want: Gmail for read-only rejection reconciliation, and Browser or Chrome control for assisted ATS forms. The local CLI and document workflow need no Codex plugin or OpenAI API key.
8. Compile, validate, render, and visually inspect the private resume and cover-letter template. Run the test suite and `job-agent privacy-scan` before publishing or sharing changes.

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
| Find and score jobs | `Run a job search for my configured target roles. Use only Hiring Cafe searches with Apply Process set to Simple Application Forms; if a relevant saved search lacks it, construct an equivalent unsaved temporary search. Report all effective filters and configured ATS exclusions first, collect up to 50 results per search, deduplicate, score and track new jobs, then stop before generating documents.` |
| Evaluate without tracking | `Quick match this job against my confirmed evidence and Base resume. Give me the grade, strongest matches, decisive gaps, and whether tailoring would help. Do not change the database or generate documents: [paste the posting or URL].` |
| Add one job and prepare it | `Copy paste: evaluate and track this job. If it meets my configured threshold, generate and verify its cover letter, choose or tailor the Base resume, and stop when it is ready. Do not submit an application: [paste the posting or URL].` |
| Generate documents in a batch | `Generate application materials for all discovered jobs. Use Base unless tailoring materially improves supported requirement coverage. Build, validate, render, and inspect every PDF, then mark only verified jobs ready.` |
| Tailor one resume | `Tailor my resume for job ID 123. Work from a copy of Base, use only confirmed evidence, explain every substantive change, compare it with Base, and keep the job unsubmitted.` |
| Assist with applications | `Let's apply to ready jobs. Preflight each live form before entering data or uploading documents. Fill only short forms with source-backed fields, leave long forms ready and report why they were held, batch unsupported questions for me, hand me every CAPTCHA, and pause at the final-submit step. Mark a job applied only after a visible confirmation or my explicit confirmation.` |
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

The Gmail workflow is optional and read-only: it does not send, label, archive, or delete messages. GitHub and security-scanning plugins are also optional and are not needed for the local release. OpenAI describes plugins as installable bundles that can include skills and connectors; see [OpenAI's Skills & Plugins documentation](https://learn.chatgpt.com/docs/skills-and-plugins). Follow the first-time checklist above before running a live workflow.

`job-agent doctor` cannot inspect Codex plugin installation, browser sign-in state, or Gmail authorization. Confirm those capabilities in Codex before asking the agent to use them.

## User configuration

`job-agent init` creates the ignored `config.local.yaml` from `config.example.yaml`. Configure:

- Target roles and experience levels
- Locations and remote preference
- Job-posting recency, default seven days
- Per-search result cap, default 50
- Application form strategy, default `short_only`
- Optional normalized ATS exclusions, default none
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

Saved searches are recommended for repeatable discovery but are not required. A useful saved-search set covers:

- Each target role or closely related role family
- Desired experience levels
- Allowed locations and remote preference
- The intended date-posted window
- **Apply Process → Simple Application Forms** when `application.form_strategy` is `short_only`

The job-search workflow first inspects relevant saved searches and reports their visible filters, including Apply Process. If no suitable saved search exists, or a relevant search lacks `Simple Application Forms` under `short_only`, it creates an equivalent unsaved temporary search from the configured roles, experience levels, locations/remote preference, date-posted window, and form strategy. It does not save or modify searches without permission, and it does not store account-specific saved-search data in Git.

The optional `application.excluded_ats` list is applied after the application URL is normalized and before a listing is inserted. The public default is empty because ATS providers are not reliable proxies for application effort. Users who do not want a particular provider can add its normalized label, for example `workday`. Greenhouse, Lever, Ashby, and all other non-excluded providers still receive a live form preflight before any candidate data or document is transmitted.

Under `short_only`, a form is eligible when it has one primary data-entry page, no account-creation requirement, no mandatory resume, employment, or education re-entry, and no lengthy questionnaire or assessment. Separate review and confirmation pages are allowed. Long or unclassifiable forms remain `ready` and unfilled unless the user explicitly overrides the policy for that named job.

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
- Hiring Cafe's Simple classification and ATS identity are useful filters, not guarantees; the live application form must still be inspected.
- Gmail reconciliation is optional and requires a connected Gmail integration; other mailbox providers are not implemented in v1.
- The agent cannot validate a claim that the candidate has not confirmed.
- Final application submission and CAPTCHA completion remain human actions.

## License

MIT. See `LICENSE`.
