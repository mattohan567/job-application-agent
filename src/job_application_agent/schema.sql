PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    role_title TEXT NOT NULL,
    link TEXT,
    description TEXT,
    date_posted TEXT,
    date_discovered TEXT NOT NULL,
    location TEXT,
    salary TEXT,
    match_score TEXT,
    recommended_resume TEXT,
    key_match_reasons TEXT,
    cover_letter_path TEXT,
    linkedin_connection INTEGER NOT NULL DEFAULT 0,
    ats_type TEXT,
    application_status TEXT NOT NULL DEFAULT 'unscored',
    tailored_resume_path TEXT,
    network_contact TEXT,
    UNIQUE(company, role_title)
);

CREATE TABLE IF NOT EXISTS tailored_resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    base_resume TEXT NOT NULL,
    tailored_resume_path TEXT NOT NULL,
    tailoring_rationale TEXT,
    keyword_gaps_addressed TEXT,
    coverage_before INTEGER,
    coverage_after INTEGER,
    date_created TEXT NOT NULL,
    FOREIGN KEY (job_id) REFERENCES jobs(id)
);
