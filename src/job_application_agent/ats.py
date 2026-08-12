from __future__ import annotations

import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from typing import Any


MIN_DESCRIPTION_LENGTH = 300
USER_AGENT = "job-application-agent/0.1"


class HTMLTextExtractor(HTMLParser):
    BLOCK_TAGS = {
        "address", "article", "blockquote", "br", "dd", "div", "dl", "dt",
        "h1", "h2", "h3", "h4", "h5", "h6", "hr", "li", "ol", "p",
        "section", "table", "td", "th", "tr", "ul",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.parts.append("\n- " if tag == "li" else "\n" if tag in self.BLOCK_TAGS else "")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def normalize_text(value: str) -> str:
    value = html.unescape(value or "")
    lines = [re.sub(r"\s+", " ", line).strip() for line in value.splitlines()]
    return "\n".join(line for line in lines if line)


def html_to_text(value: Any) -> str:
    parser = HTMLTextExtractor()
    parser.feed(str(value or ""))
    return normalize_text("".join(parser.parts))


def fetch_json(url: str) -> dict[str, Any] | list[Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def token_to_company(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[-_]+", " ", value)).strip().title()


def iso_date(value: Any) -> str:
    if not value:
        return ""
    text = str(value)
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return text[:10] if re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", text) else ""


def extract_salary(text: str) -> str:
    patterns = (
        r"\$\s?\d{2,3}(?:,\d{3})?(?:\.\d+)?\s*(?:-|to|–)\s*\$?\s?\d{2,3}(?:,\d{3})?(?:\.\d+)?(?:\s*(?:per year|annually|/year|/yr))?",
        r"\$\s?\d{2,3}(?:\.\d+)?[kK]\s*(?:-|to|–)\s*\$?\s?\d{2,3}(?:\.\d+)?[kK]",
    )
    for pattern in patterns:
        match = re.search(pattern, text or "", flags=re.IGNORECASE)
        if match:
            return normalize_text(match.group(0))
    return ""


def build_description(*sections: tuple[str, Any]) -> str:
    parts: list[str] = []
    for label, value in sections:
        text = normalize_text(str(value or ""))
        if not text:
            continue
        parts.append(f"{label}\n{text}" if label else text)
    return "\n\n".join(parts)


def complete_result(result: dict[str, Any]) -> dict[str, Any]:
    description = str(result.get("description") or "").strip()
    required = bool(result.get("company") and result.get("role_title") and description)
    result["description"] = description
    result["complete"] = required and len(description) >= MIN_DESCRIPTION_LENGTH
    if required and not result["complete"]:
        result["fallback_reason"] = f"description is only {len(description)} characters"
    return result


def unsupported(url: str, reason: str = "Unsupported ATS URL", ats_type: str = "unknown") -> dict[str, Any]:
    return {
        "success": False,
        "complete": False,
        "ats_type": ats_type,
        "source_url": url,
        "fallback_reason": reason,
    }


def error_result(url: str, ats_type: str, api_url: str, error: Exception) -> dict[str, Any]:
    return {
        "success": False,
        "complete": False,
        "ats_type": ats_type,
        "source_url": url,
        "api_url": api_url,
        "fallback_reason": f"{type(error).__name__}: {error}",
    }


def parse_greenhouse_url(url: str) -> tuple[str, str] | None:
    parsed = urllib.parse.urlparse(url)
    if parsed.netloc.lower() not in {"boards.greenhouse.io", "job-boards.greenhouse.io"}:
        return None
    query = urllib.parse.parse_qs(parsed.query)
    parts = [urllib.parse.unquote(part) for part in parsed.path.split("/") if part]
    board = parts[0] if parts else ""
    job_id = parts[2] if len(parts) >= 3 and parts[1] == "jobs" else ""
    if parts[:2] == ["embed", "job_app"]:
        board = (query.get("for") or [""])[0]
        job_id = (query.get("token") or query.get("gh_jid") or [""])[0]
    elif not job_id:
        job_id = (query.get("gh_jid") or query.get("token") or [""])[0]
    return (board, job_id) if board and job_id else None


def fetch_greenhouse(url: str) -> dict[str, Any]:
    parsed = parse_greenhouse_url(url)
    if not parsed:
        return unsupported(url, "Could not identify Greenhouse board token and job id", "greenhouse")
    board, job_id = parsed
    api_url = (
        "https://boards-api.greenhouse.io/v1/boards/"
        f"{urllib.parse.quote(board, safe='')}/jobs/{urllib.parse.quote(job_id, safe='')}?pay_transparency=true"
    )
    try:
        data = fetch_json(api_url)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as error:
        return error_result(url, "greenhouse", api_url, error)
    if not isinstance(data, dict):
        return unsupported(url, "Greenhouse API returned an unexpected payload", "greenhouse")
    location_data = data.get("location") if isinstance(data.get("location"), dict) else {}
    body = html_to_text(data.get("content") or "")
    salary = extract_salary(body)
    company = normalize_text(str(data.get("company_name") or "")) or token_to_company(board)
    title = normalize_text(str(data.get("title") or ""))
    location = normalize_text(str(location_data.get("name") or ""))
    return complete_result(
        {
            "success": True,
            "ats_type": "greenhouse",
            "source_url": url,
            "api_url": api_url,
            "company": company,
            "role_title": title,
            "location": location,
            "salary": salary,
            "date_posted": iso_date(data.get("first_published")),
            "application_link": data.get("absolute_url") or url,
            "description": build_description(
                ("Company", company), ("Role Title", title), ("Location", location),
                ("Salary", salary), ("Job Description", body),
            ),
        }
    )


def parse_lever_url(url: str) -> tuple[str, str, str] | None:
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower()
    if host not in {"jobs.lever.co", "jobs.eu.lever.co"}:
        return None
    parts = [urllib.parse.unquote(part) for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        return None
    return parts[0], parts[1], "api.eu.lever.co" if host == "jobs.eu.lever.co" else "api.lever.co"


def fetch_lever(url: str) -> dict[str, Any]:
    parsed = parse_lever_url(url)
    if not parsed:
        return unsupported(url, "Could not identify Lever site and posting id", "lever")
    site, posting_id, api_host = parsed
    api_url = f"https://{api_host}/v0/postings/{urllib.parse.quote(site, safe='')}/{urllib.parse.quote(posting_id, safe='')}?mode=json"
    try:
        data = fetch_json(api_url)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as error:
        return error_result(url, "lever", api_url, error)
    if not isinstance(data, dict):
        return unsupported(url, "Lever API returned an unexpected payload", "lever")
    categories = data.get("categories") if isinstance(data.get("categories"), dict) else {}
    sections: list[str] = [normalize_text(str(data.get("descriptionPlain") or ""))]
    for section in data.get("lists") or []:
        if isinstance(section, dict):
            sections.append(build_description((str(section.get("text") or ""), html_to_text(section.get("content") or ""))))
    sections.append(normalize_text(str(data.get("additionalPlain") or "")))
    body = "\n\n".join(section for section in sections if section)
    company = token_to_company(site)
    title = normalize_text(str(data.get("text") or ""))
    location = normalize_text(str(categories.get("location") or ""))
    salary = extract_salary(body)
    return complete_result(
        {
            "success": True,
            "ats_type": "lever",
            "source_url": url,
            "api_url": api_url,
            "company": company,
            "role_title": title,
            "location": location,
            "salary": salary,
            "date_posted": "",
            "application_link": data.get("applyUrl") or data.get("hostedUrl") or url,
            "description": build_description(
                ("Company", company), ("Role Title", title), ("Location", location),
                ("Team", categories.get("team") or ""), ("Department", categories.get("department") or ""),
                ("Commitment", categories.get("commitment") or ""), ("Job Description", body),
            ),
        }
    )


def parse_ashby_url(url: str) -> tuple[str, str] | None:
    parsed = urllib.parse.urlparse(url)
    if parsed.netloc.lower() != "jobs.ashbyhq.com":
        return None
    parts = [urllib.parse.unquote(part) for part in parsed.path.split("/") if part]
    return (parts[0], parts[1]) if len(parts) >= 2 else None


def _ashby_matches(job: dict[str, Any], job_id: str) -> bool:
    if str(job.get("id") or "") == job_id:
        return True
    return any(job_id in urllib.parse.urlparse(str(job.get(key) or "")).path.split("/") for key in ("jobUrl", "applyUrl"))


def fetch_ashby(url: str) -> dict[str, Any]:
    parsed = parse_ashby_url(url)
    if not parsed:
        return unsupported(url, "Could not identify Ashby board and posting id", "ashby")
    board, job_id = parsed
    api_url = f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(board, safe='')}?includeCompensation=true"
    try:
        data = fetch_json(api_url)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as error:
        return error_result(url, "ashby", api_url, error)
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        return unsupported(url, "Ashby API returned an unexpected payload", "ashby")
    job = next((item for item in data["jobs"] if isinstance(item, dict) and _ashby_matches(item, job_id)), None)
    if not job:
        return unsupported(url, "Ashby job was not found on the public board", "ashby")
    body = normalize_text(str(job.get("descriptionPlain") or "")) or html_to_text(job.get("descriptionHtml") or "")
    company = token_to_company(board)
    title = normalize_text(str(job.get("title") or ""))
    location = normalize_text(str(job.get("location") or ""))
    salary = extract_salary(body)
    return complete_result(
        {
            "success": True,
            "ats_type": "ashby",
            "source_url": url,
            "api_url": api_url,
            "company": company,
            "role_title": title,
            "location": location,
            "salary": salary,
            "date_posted": iso_date(job.get("publishedAt")),
            "application_link": job.get("applyUrl") or job.get("jobUrl") or url,
            "description": build_description(
                ("Company", company), ("Role Title", title), ("Location", location),
                ("Department", job.get("department") or ""), ("Team", job.get("team") or ""),
                ("Employment Type", job.get("employmentType") or ""),
                ("Workplace Type", job.get("workplaceType") or ""),
                ("Salary", salary), ("Job Description", body),
            ),
        }
    )


def fetch_posting(url: str) -> dict[str, Any]:
    host = urllib.parse.urlparse(url).netloc.lower()
    if host in {"boards.greenhouse.io", "job-boards.greenhouse.io"}:
        return fetch_greenhouse(url)
    if host in {"jobs.lever.co", "jobs.eu.lever.co"}:
        return fetch_lever(url)
    if host == "jobs.ashbyhq.com":
        return fetch_ashby(url)
    return unsupported(url)
