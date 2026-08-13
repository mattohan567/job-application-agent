# Hiring Cafe Job Search Workflow

Discover roles from Hiring Cafe, preserve complete postings, score only this run's new records, and write the local database. Document generation remains a separate step.

## Required context

Read `shared_rules.md`, `config.local.yaml`, `career_evidence.md`, the base resume, and `.schema jobs`.

Use the browser surface containing the user's authenticated Hiring Cafe session. Do not inspect cookies, credentials, local storage, or browser profiles. If no authenticated surface exists, ask the user to sign in and report when ready.

## 1. Resolve search preferences

Required preferences:

- One or more target roles
- Experience levels
- Locations and remote preference
- Date-posted window
- Maximum results per search
- Application form strategy and excluded ATS types

If any are missing, ask once and save the confirmed values in `config.local.yaml`.

## 2. Use saved searches or construct temporary searches

Open the saved-search panel and inspect visible search names and filter chips.

- Use saved searches whose roles and filters are compatible with the current preferences.
- Under the default `short_only` strategy, a compatible saved search must show `Apply Process: Simple Application Forms`.
- Report every effective role, experience, location/remote, date, Apply Process, and configured ATS-exclusion filter before collecting results.
- Do not silently alter or save a search.

If no relevant saved search exists, or a relevant saved search lacks `Simple Application Forms` under `short_only`, construct an equivalent unsaved temporary search using the configured filters and add `Simple Application Forms`. Use one role query at a time when the UI cannot express the role list reliably. Do not click "save search" without permission. If the strict temporary search cannot be reproduced reliably, stop and ask instead of weakening the policy.

## 3. Collect listings

For each selected or constructed search:

1. Load results until the configured result cap or the end of the date window.
2. Collect unique Hiring Cafe listing URLs.
3. Deduplicate across searches.
4. Write a private run manifest with search filters, source URLs, outcomes, and newly inserted IDs.

For each listing, capture the visible company, exact title, application link, location, salary, and posting date, then normalize its ATS type. If that type appears in `application.excluded_ats`, record the listing and exclusion reason in the private run manifest and stop before description extraction, scoring, or insertion. Otherwise capture the full unabridged description. Prefer `job-agent fetch` when the normalized application URL is a supported public ATS; otherwise read the narrowest authoritative visible description container.

Never call an application-submission endpoint.

## 4. Insert and deduplicate

Before doing expensive work, check normalized application URL and company/title against the database. Do not alter existing `applied`, `interviewing`, `skipped`, `rejected`, or `interviewed_rejected` rows when a listing reappears.

Insert new full postings with `job-agent jobs add`. Use one unique private description file per listing.

## 5. Score only new jobs

Evaluate each newly inserted job against confirmed career evidence and the base resume.

Consider:

- Required responsibilities and transferable evidence
- Required years, credentials, licenses, and work authorization
- Location and work-mode compatibility
- Required and preferred skills
- Domain gaps and unsupported claims
- Scope/seniority alignment

Assign A+ through F and record three concise match/gap reasons. Use the configured threshold, B- by default:

```bash
job-agent jobs score --job-id ID --grade B+ \
  --reason 'Confirmed evidence for the primary responsibility' \
  --reason 'Meets the required experience level' \
  --reason 'One preferred domain skill is missing'
# Review, then repeat with --execute.
```

Qualifying jobs become `discovered`; weaker jobs become `skipped`. Never invent evidence to raise a score.

## 6. Verify and report

Verify descriptions, normalized links, score/status coverage, duplicate preservation, status totals, and database integrity. Report effective Apply Process and ATS-exclusion filters, unique listings, policy exclusions, inserted rows, duplicates, grade distribution, discovered/skipped totals, and confirmed keyword gaps.
