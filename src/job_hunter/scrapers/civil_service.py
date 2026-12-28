"""Scraper and HTML parser for UK Civil Service Jobs (civilservicejobs.service.gov.uk)."""

from __future__ import annotations

import logging
import re
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from job_hunter.config import HttpConfig, SourceConfig
from job_hunter.models import JobPosting
from job_hunter.scrapers.base import (
    PoliteHttpClient,
    clean_whitespace,
    extract_grade_or_band,
    parse_salary_range,
    parse_uk_date,
)

logger = logging.getLogger(__name__)

BASE_URL = "https://www.civilservicejobs.service.gov.uk"
SEARCH_URL = f"{BASE_URL}/csr/esearch.cgi"
DETAIL_URL_TEMPLATE = f"{BASE_URL}/csr/jobs.cgi?jcode={{jcode}}"
JCODE_RE = re.compile(r"jcode=(\d+)")


def _extract_jcode(href: str) -> str | None:
    parsed = urlparse(href)
    qs = parse_qs(parsed.query)
    if "jcode" in qs and qs["jcode"]:
        return qs["jcode"][0]
    match = JCODE_RE.search(href)
    return match.group(1) if match else None


def parse_civil_service_results_html(html: str) -> list[JobPosting]:
    """Parse a Civil Service Jobs search results HTML page into JobPosting objects."""
    soup = BeautifulSoup(html, "lxml")
    cards = soup.select(
        "li.search-results-job-box, div.search-results-job-box, ul.search-results > li"
    )
    postings: list[JobPosting] = []

    for card in cards:
        link = card.select_one(
            "h3 a[href*='jcode='], a.search-results-job-box-title[href], a[href*='jobs.cgi']"
        )
        if not link or not link.get("href"):
            continue

        href = str(link["href"])
        jcode = _extract_jcode(href)
        if not jcode:
            continue

        canonical_url = (
            DETAIL_URL_TEMPLATE.format(jcode=jcode) if jcode else urljoin(BASE_URL, href)
        )
        title = clean_whitespace(link.get_text(" ")) or "Untitled role"

        dept_el = card.select_one(".search-results-job-whofor, .search-results-department")
        loc_el = card.select_one(".search-results-job-location, .search-results-location")
        sal_el = card.select_one(".search-results-job-salary, .search-results-salary")
        grade_el = card.select_one(".search-results-job-grade, .search-results-grade")
        close_el = card.select_one(".search-results-job-closing, .search-results-closing")
        pattern_el = card.select_one(".search-results-job-pattern, .search-results-pattern")
        summary_el = card.select_one(".search-results-job-summary, .search-results-description, p")

        employer = clean_whitespace(dept_el.get_text(" ")) if dept_el else None
        location = clean_whitespace(loc_el.get_text(" ")) if loc_el else None
        salary_text = clean_whitespace(sal_el.get_text(" ")) if sal_el else None
        salary_min, salary_max = parse_salary_range(salary_text)
        raw_grade = clean_whitespace(grade_el.get_text(" ")) if grade_el else None
        description = clean_whitespace(summary_el.get_text(" ")) if summary_el else None
        grade_or_band = (
            extract_grade_or_band(" ".join(filter(None, [raw_grade, title, description])))
            or raw_grade
        )

        postings.append(
            JobPosting(
                source="civil_service",
                external_id=jcode,
                url=canonical_url,
                title=title,
                employer=employer,
                location=location,
                salary_text=salary_text,
                salary_min=salary_min,
                salary_max=salary_max,
                grade_or_band=grade_or_band,
                contract_type=None,
                working_pattern=clean_whitespace(pattern_el.get_text(" ")) if pattern_el else None,
                description=description,
                closing_at=parse_uk_date(close_el.get_text(" ")) if close_el else None,
            )
        )

    return postings


class CivilServiceScraper:
    """Scrapes public UK Civil Service Jobs search results."""

    source = "civil_service"

    def __init__(self, source_config: SourceConfig, http_config: HttpConfig) -> None:
        self.source_config = source_config
        self.http_config = http_config

    def scrape(self) -> list[JobPosting]:
        if not self.source_config.enabled:
            return []

        seen: dict[str, JobPosting] = {}
        with PoliteHttpClient(self.http_config) as client:
            for keyword in self.source_config.search_keywords:
                for page in range(1, self.source_config.max_pages_per_keyword + 1):
                    params: dict[str, str | int] = {
                        "search_slice": "1",
                        "what": keyword,
                        "page": page,
                    }
                    logger.info("Fetching Civil Service Jobs keyword=%r page=%d", keyword, page)
                    html = client.get_text(SEARCH_URL, params=params)
                    page_jobs = parse_civil_service_results_html(html)
                    if not page_jobs:
                        break
                    for job in page_jobs:
                        seen.setdefault(job.external_id, job)

        return list(seen.values())
