from __future__ import annotations

from job_application_agent import ats


BODY = " ".join(["Responsibilities qualifications reporting analysis coordination communication."] * 12)


def test_parse_supported_urls() -> None:
    assert ats.parse_greenhouse_url("https://job-boards.greenhouse.io/acme/jobs/123") == ("acme", "123")
    assert ats.parse_lever_url("https://jobs.lever.co/acme/abc") == ("acme", "abc", "api.lever.co")
    assert ats.parse_ashby_url("https://jobs.ashbyhq.com/acme/job-id") == ("acme", "job-id")


def test_greenhouse_normalization(monkeypatch) -> None:
    monkeypatch.setattr(
        ats,
        "fetch_json",
        lambda url: {
            "company_name": "Example Company",
            "title": "Program Analyst",
            "location": {"name": "Remote"},
            "content": f"<p>{BODY}</p>",
            "first_published": "2026-08-01T12:00:00Z",
            "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/123",
        },
    )
    result = ats.fetch_posting("https://job-boards.greenhouse.io/acme/jobs/123")
    assert result["success"] is True
    assert result["complete"] is True
    assert result["company"] == "Example Company"
    assert result["date_posted"] == "2026-08-01"


def test_lever_and_ashby_normalization(monkeypatch) -> None:
    lever = {
        "text": "Operations Coordinator",
        "descriptionPlain": BODY,
        "categories": {"location": "Remote", "team": "Operations"},
        "applyUrl": "https://jobs.lever.co/acme/abc/apply",
        "lists": [],
    }
    monkeypatch.setattr(ats, "fetch_json", lambda url: lever)
    assert ats.fetch_posting("https://jobs.lever.co/acme/abc")["complete"] is True

    ashby = {
        "jobs": [
            {
                "id": "job-id",
                "title": "Project Manager",
                "location": "Example City",
                "descriptionPlain": BODY,
                "jobUrl": "https://jobs.ashbyhq.com/acme/job-id",
                "applyUrl": "https://jobs.ashbyhq.com/acme/job-id/application",
            }
        ]
    }
    monkeypatch.setattr(ats, "fetch_json", lambda url: ashby)
    assert ats.fetch_posting("https://jobs.ashbyhq.com/acme/job-id")["complete"] is True


def test_unsupported_provider() -> None:
    result = ats.fetch_posting("https://example.com/jobs/1")
    assert result["success"] is False
    assert result["complete"] is False
