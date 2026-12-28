"""Job filtering rules driven by SearchProfile configuration."""

from __future__ import annotations

import re

from job_hunter.config import SearchProfile
from job_hunter.models import JobPosting


def _contains_term(haystack: str, term: str) -> bool:
    """Case-insensitive match using word boundaries for short tokens."""
    t = term.strip()
    if not t:
        return False
    if len(t) <= 3:
        return re.search(rf"\b{re.escape(t)}\b", haystack, flags=re.IGNORECASE) is not None
    return t.lower() in haystack.lower()


def _matches_postcode_prefix(location: str, prefix: str) -> bool:
    """Match UK outward postcode prefixes like CF or NP (e.g. 'CF10 1EP', 'NP20')."""
    if len(prefix) == 2 and prefix.isupper() and prefix.isalpha():
        return re.search(rf"\b{prefix}\d{{1,2}}\b", location) is not None
    return _contains_term(location, prefix)


def match_keywords(job: JobPosting, profile: SearchProfile) -> list[str]:
    """Return list of configured keywords matched in title or description."""
    haystack = " ".join(part for part in [job.title, job.description or ""] if part)
    matched: list[str] = []
    for kw in profile.keywords:
        if _contains_term(haystack, kw):
            matched.append(kw)
    return matched


def is_excluded_title(job: JobPosting, profile: SearchProfile) -> bool:
    """Return True if the job title contains any excluded term."""
    return any(_contains_term(job.title, term) for term in profile.exclude_title_terms)


def matches_location(job: JobPosting, profile: SearchProfile) -> bool:
    """Check if job is within Cardiff radius (nearby_locations) or fully remote.

    Hybrid and "flexible working" roles only pass when also located in
    `base_city` or `nearby_locations`, so distant office roles (e.g. London
    hybrid) are excluded.
    """
    loc_cfg = profile.location
    if not loc_cfg.nearby_locations and not loc_cfg.include_hybrid and not loc_cfg.include_remote:
        return True

    combined = " ".join(
        part for part in [job.location or "", job.working_pattern or "", job.description or ""]
    )
    location_text = job.location or ""

    # Only truly remote / home-based terms bypass the location check.
    remote_terms = [
        t for t in loc_cfg.flexible_terms if t.strip().lower() not in {"hybrid", "flexible"}
    ]
    if loc_cfg.include_remote and any(_contains_term(combined, term) for term in remote_terms):
        return True

    is_nearby = False
    if location_text:
        if _contains_term(location_text, loc_cfg.base_city):
            is_nearby = True
        elif any(
            _matches_postcode_prefix(location_text, nearby) for nearby in loc_cfg.nearby_locations
        ):
            is_nearby = True

    if not is_nearby:
        return False

    if not loc_cfg.include_hybrid and _contains_term(combined, "hybrid"):
        return False

    return True


def matches_salary_or_grade(job: JobPosting, profile: SearchProfile) -> bool:
    """Check minimum salary (e.g. NHS Wales Band 7 £50,129+) or target band/grade."""
    sal_cfg = profile.salary

    # Explicit band/grade match passes immediately.
    if job.grade_or_band:
        target_grades = sal_cfg.nhs_bands + sal_cfg.civil_service_grades
        if any(_contains_term(job.grade_or_band, g) for g in target_grades):
            return True

    # Numeric salary check (use salary_max when available so overlapping ranges pass).
    if job.salary_max is not None:
        return job.salary_max >= sal_cfg.min_annual_gbp
    if job.salary_min is not None:
        return job.salary_min >= sal_cfg.min_annual_gbp

    # Undisclosed salary/grade fallback.
    return sal_cfg.include_undisclosed


def filter_jobs(jobs: list[JobPosting], profile: SearchProfile) -> list[JobPosting]:
    """Filter jobs according to the SearchProfile and attach matched_terms."""
    kept: list[JobPosting] = []
    for job in jobs:
        if is_excluded_title(job, profile):
            continue
        matched = match_keywords(job, profile)
        if profile.keywords and not matched:
            continue
        if not matches_location(job, profile):
            continue
        if not matches_salary_or_grade(job, profile):
            continue
        job.matched_terms = matched
        kept.append(job)
    return kept
