from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal


@dataclass(frozen=True)
class FormAssessment:
    classification: Literal["short", "long"]
    reasons: tuple[str, ...]
    hold_status: Literal["ready"] | None

    @property
    def eligible(self) -> bool:
        return self.classification == "short"


def hiring_cafe_search_mode(
    *,
    form_strategy: str,
    has_relevant_saved_search: bool,
    saved_search_is_simple: bool = False,
) -> Literal["saved", "temporary", "temporary_simple"]:
    strategy = str(form_strategy).strip().lower()
    if strategy not in {"short_only", "any"}:
        raise ValueError("form_strategy must be 'short_only' or 'any'")
    if has_relevant_saved_search and (strategy == "any" or saved_search_is_simple):
        return "saved"
    return "temporary_simple" if strategy == "short_only" else "temporary"


def normalize_excluded_ats(values: object) -> tuple[str, ...]:
    if not isinstance(values, list):
        raise ValueError("application.excluded_ats must be a list")
    normalized: list[str] = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("application.excluded_ats entries must be nonempty strings")
        ats = value.strip().lower()
        if ats not in normalized:
            normalized.append(ats)
    return tuple(normalized)


def is_ats_excluded(ats_type: str | None, excluded_ats: Iterable[str]) -> bool:
    normalized = str(ats_type or "unknown").strip().lower()
    return normalized in {str(value).strip().lower() for value in excluded_ats}


def assess_application_form(
    *,
    primary_data_entry_pages: int = 1,
    requires_account: bool = False,
    requires_resume_reentry: bool = False,
    requires_employment_reentry: bool = False,
    requires_education_reentry: bool = False,
    has_lengthy_questionnaire: bool = False,
    requires_assessment: bool = False,
) -> FormAssessment:
    if primary_data_entry_pages < 1:
        raise ValueError("primary_data_entry_pages must be at least 1")

    reasons: list[str] = []
    if primary_data_entry_pages > 1:
        reasons.append("multiple primary data-entry pages")
    if requires_account:
        reasons.append("account creation or sign-in required")
    if requires_resume_reentry:
        reasons.append("manual resume re-entry required")
    if requires_employment_reentry:
        reasons.append("manual employment-history re-entry required")
    if requires_education_reentry:
        reasons.append("manual education-history re-entry required")
    if has_lengthy_questionnaire:
        reasons.append("lengthy questionnaire required")
    if requires_assessment:
        reasons.append("assessment required")

    if reasons:
        return FormAssessment(classification="long", reasons=tuple(reasons), hold_status="ready")
    return FormAssessment(classification="short", reasons=(), hold_status=None)
