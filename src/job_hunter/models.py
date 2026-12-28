"""Pydantic domain models for job postings and scrape runs."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

JobSource = Literal["nhs_jobs", "civil_service"]


class JobPosting(BaseModel):
    """Normalized representation of a job posting across sources."""

    source: JobSource
    external_id: str
    url: str
    title: str
    employer: str | None = None
    location: str | None = None
    salary_text: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    grade_or_band: str | None = None
    contract_type: str | None = None
    working_pattern: str | None = None
    description: str | None = None
    matched_terms: list[str] = Field(default_factory=list)
    posted_at: datetime | None = None
    closing_at: datetime | None = None

    def compute_hash(self) -> str:
        """Return a stable SHA-256 digest of mutable job fields."""
        payload = "|".join(
            [
                self.source,
                self.external_id,
                self.title,
                self.employer or "",
                self.location or "",
                self.salary_text or "",
                self.grade_or_band or "",
                self.contract_type or "",
                self.working_pattern or "",
                self.description or "",
                self.closing_at.isoformat() if self.closing_at else "",
            ]
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ScrapeResult(BaseModel):
    """Summary of a single source scrape execution."""

    source: JobSource
    jobs_found: int = 0
    jobs_kept: int = 0
    jobs_upserted: int = 0
    jobs_pruned: int = 0
    errors: list[str] = Field(default_factory=list)
