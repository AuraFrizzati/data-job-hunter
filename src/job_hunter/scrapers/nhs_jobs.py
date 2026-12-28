"""Scraper and HTML parser for NHS Jobs (jobs.nhs.uk)."""

from __future__ import annotations

import logging
import re
from urllib.parse import urljoin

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

BASE_URL = "https://www.jobs.nhs.uk"
SEARCH_URL = f"{BASE_URL}/candidate/search/results"
VACANCY_ID_RE = re.compile(r"/candidate/jobadvert/([A-Za-z0-9\-]+)")


def _select_first_text(card, *selectors: str) -> str | None:
    for selector in selectors:
        el = card.select_one(selector)
        if el is not None:
            return clean_whitespace(el.get_text(" "))
    return None


def parse_nhs_results_html(html: str) -> list[JobPosting]:
    """Parse an NHS Jobs search results HTML page into JobPosting objects."""
    soup = BeautifulSoup(html, "lxml")
    cards = soup.select(
        "li.nhsuk-list-panel.search-result, li.search-result, article.search-result"
    )
    postings: list[JobPosting] = []

    for card in cards:
        link = card.select_one(
            "a[data-test='search-result-job-title'], h2 a[href*='/candidate/jobadvert/'], a[href*='/candidate/jobadvert/']"
        )
        if not link or not link.get("href"):
            continue

        href = str(link["href"])
        full_url = urljoin(BASE_URL, href)
        id_match = VACANCY_ID_RE.search(href)
        external_id = id_match.group(1) if id_match else href.rstrip("/").split("/")[-1]

        title = clean_whitespace(link.get_text(" ")) or "Untitled role"
        employer = _select_first_text(
            card,
            "[data-test='search-result-location'] h3",
            "h3.nhsuk-u-font-weight-bold",
        )
        location = _select_first_text(
            card,
            "[data-test='search-result-location'] .location-font-size",
            "[data-test='search-result-location']",
        )
        if employer and location and location.startswith(employer):
            location = clean_whitespace(location[len(employer) :])

        salary_text = _select_first_text(
            card,
            "[data-test='search-result-salary'] strong",
            "[data-test='search-result-salary']",
        )
        posted_text = _select_first_text(
            card,
            "[data-test='search-result-publicationDate'] strong",
            "[data-test='search-result-publicationDate']",
        )
        closing_text = _select_first_text(
            card,
            "[data-test='search-result-closingDate'] strong",
            "[data-test='search-result-closingDate']",
        )
        contract_type = _select_first_text(
            card,
            "[data-test='search-result-jobType'] strong",
            "[data-test='search-result-jobType']",
        )
        working_pattern = _select_first_text(
            card,
            "[data-test='search-result-workingPattern'] strong",
            "[data-test='search-result-workingPattern']",
        )
        description = _select_first_text(
            card,
            "[data-test='search-result-description']",
            ".search-result-description",
            "p",
        )

        salary_min, salary_max = parse_salary_range(salary_text)
        grade_or_band = extract_grade_or_band(
            " ".join(filter(None, [title, description, salary_text]))
        )

        postings.append(
            JobPosting(
                source="nhs_jobs",
                external_id=external_id,
                url=full_url,
                title=title,
                employer=employer,
                location=location,
                salary_text=salary_text,
                salary_min=salary_min,
                salary_max=salary_max,
                grade_or_band=grade_or_band,
                contract_type=contract_type,
                working_pattern=working_pattern,
                description=description,
                posted_at=parse_uk_date(posted_text),
                closing_at=parse_uk_date(closing_text),
            )
        )

    return postings


class NHSJobsScraper:
    """Scrapes public NHS Jobs search results."""

    source = "nhs_jobs"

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
                        "keyword": keyword,
                        "language": "en",
                        "sort": "publicationDateDesc",
                        "page": page,
                    }
                    logger.info("Fetching NHS Jobs keyword=%r page=%d", keyword, page)
                    html = client.get_text(SEARCH_URL, params=params)
                    page_jobs = parse_nhs_results_html(html)
                    if not page_jobs:
                        break
                    for job in page_jobs:
                        seen.setdefault(job.external_id, job)

        return list(seen.values())
