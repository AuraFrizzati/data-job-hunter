"""Shared HTTP client and parsing helpers for job board scrapers."""

from __future__ import annotations

import re
import time
from datetime import UTC, datetime
from typing import Protocol

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from job_hunter.config import HttpConfig
from job_hunter.models import JobPosting

SALARY_AMOUNT_RE = re.compile(r"£\s*([0-9]{1,3}(?:,[0-9]{3})+|[0-9]{4,6})(?:\.[0-9]+)?")
NHS_BAND_RE = re.compile(r"\bBand\s*(\d+[a-d]?)\b", flags=re.IGNORECASE)
CS_GRADE_RE = re.compile(
    r"\b(AO|EO|HEO|SEO|Grade\s*[67]|G[67]|SCS\s*[1-4]?)\b", flags=re.IGNORECASE
)

DATE_FORMATS = (
    "%d %B %Y",
    "%d %b %Y",
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%H:%M on %d %B %Y",
    "%d %B %Y %H:%M",
)


class BaseScraper(Protocol):
    """Protocol implemented by all job board scrapers."""

    source: str

    def scrape(self) -> list[JobPosting]:
        """Fetch and return normalized postings from the source."""
        ...


class PoliteHttpClient:
    """Thin httpx wrapper with user-agent, delay, timeouts, and retries."""

    def __init__(self, config: HttpConfig) -> None:
        self.config = config
        self._last_request_at = 0.0
        self._client = httpx.Client(
            headers={"User-Agent": config.user_agent, "Accept-Language": "en-GB,en;q=0.9"},
            timeout=config.timeout_seconds,
            follow_redirects=True,
        )

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        wait = self.config.delay_seconds - elapsed
        if wait > 0:
            time.sleep(wait)
        self._last_request_at = time.monotonic()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def get_text(self, url: str, params: dict[str, str | int] | None = None) -> str:
        self._throttle()
        response = self._client.get(url, params=params)
        response.raise_for_status()
        return response.text

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> PoliteHttpClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


def parse_salary_range(text: str | None) -> tuple[int | None, int | None]:
    """Extract annual GBP (min, max) from salary text when possible."""
    if not text:
        return None, None
    amounts = [int(match.replace(",", "")) for match in SALARY_AMOUNT_RE.findall(text)]
    if not amounts:
        return None, None
    # Filter out obvious hourly/daily rates (< £10,000) unless clearly annual.
    annual = [a for a in amounts if a >= 10000]
    if not annual:
        return None, None
    return min(annual), max(annual)


def extract_grade_or_band(text: str | None) -> str | None:
    """Detect NHS Agenda for Change band or UK Civil Service grade."""
    if not text:
        return None
    nhs_match = NHS_BAND_RE.search(text)
    if nhs_match:
        return f"Band {nhs_match.group(1).lower()}"
    cs_match = CS_GRADE_RE.search(text)
    if cs_match:
        raw = re.sub(r"\s+", " ", cs_match.group(1).strip())
        if raw.upper() in {"AO", "EO", "HEO", "SEO", "G6", "G7"}:
            return raw.upper()
        if raw.lower().startswith("grade"):
            return f"Grade {raw.split()[-1]}"
        return raw.upper()
    return None


def parse_uk_date(text: str | None) -> datetime | None:
    """Parse common UK job-board date formats into timezone-aware UTC datetimes."""
    if not text:
        return None
    cleaned = re.sub(
        r"^(?:Date posted|Closing date|Closes|Posted)[:\s]*", "", text.strip(), flags=re.I
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def clean_whitespace(text: str | None) -> str | None:
    if not text:
        return None
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned or None
