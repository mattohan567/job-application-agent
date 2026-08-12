# Synthetic end-to-end walkthrough

This example uses only fictional candidate and company data.

1. Run `job-agent init`.
2. Put a fictional old resume in a temporary location and extract it into `workspace/private/intake/extracted_sources.md`.
3. Review the extracted evidence and replace every `VERIFY` value in the private profiles.
4. Generate and validate `workspace/materials/base_resume.tex` and `.pdf` plus the cover-letter template.
5. Add `examples/sample_job.txt` with `job-agent jobs add`.
6. Score it in the agent workflow and move it from `unscored` to `discovered`.
7. Produce job-specific materials and move it to `ready`.
8. After a simulated visible confirmation, move it to `applied` with `--confirmed-submission`.
9. For one synthetic job, run `job-agent jobs reject --job-id ID --execute` to demonstrate rejection without an interview.
10. For a second synthetic job, run `job-agent jobs interview --job-id ID --execute`.
11. Run `job-agent jobs reject --job-id ID --interviewed --execute` for the second job to demonstrate rejection after an interview.
12. Inspect `job-agent jobs report`, confirm the outcomes are counted separately, archive the generated documents, and run `job-agent privacy-scan`.
