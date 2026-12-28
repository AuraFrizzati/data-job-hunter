"""Configuration loader for search profiles and environment variables."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

DEFAULT_PROFILE_PATH = Path("config/search_profiles.yaml")
EXAMPLE_PROFILE_PATH = Path("config/search_profiles.example.yaml")


class LocationConfig(BaseModel):
    base_city: str = "Cardiff"
    radius_miles: int = 25
    include_hybrid: bool = True
    include_remote: bool = True
    nearby_locations: list[str] = Field(default_factory=list)
    flexible_terms: list[str] = Field(
        default_factory=lambda: [
            "hybrid",
            "remote",
            "home based",
            "home-based",
            "homeworking",
            "flexible",
        ]
    )


class SalaryConfig(BaseModel):
    min_annual_gbp: int = 50000
    include_undisclosed: bool = True
    nhs_bands: list[str] = Field(default_factory=list)
    civil_service_grades: list[str] = Field(default_factory=list)


class SourceConfig(BaseModel):
    enabled: bool = True
    max_pages_per_keyword: int = 3
    search_keywords: list[str] = Field(default_factory=list)


class SourcesConfig(BaseModel):
    nhs_jobs: SourceConfig = Field(default_factory=SourceConfig)
    civil_service: SourceConfig = Field(default_factory=SourceConfig)


class HttpConfig(BaseModel):
    delay_seconds: float = 1.5
    timeout_seconds: float = 25.0
    user_agent: str = "data-job-hunter/0.1 (+https://github.com/AuraFrizzati/data-job-hunter)"


class DigestConfig(BaseModel):
    enabled: bool = True
    lookback_days: int = 7
    closing_soon_days: int = 7
    max_jobs: int = 30


class SearchProfile(BaseModel):
    retention_days: int = 30
    keywords: list[str] = Field(default_factory=list)
    exclude_title_terms: list[str] = Field(default_factory=list)
    location: LocationConfig = Field(default_factory=LocationConfig)
    salary: SalaryConfig = Field(default_factory=SalaryConfig)
    sources: SourcesConfig = Field(default_factory=SourcesConfig)
    http: HttpConfig = Field(default_factory=HttpConfig)
    digest: DigestConfig = Field(default_factory=DigestConfig)


def load_profile(path: str | Path | None = None) -> SearchProfile:
    """Load a SearchProfile from YAML, falling back to the example template."""
    if path is not None:
        profile_path = Path(path)
    elif os.getenv("SEARCH_PROFILE_PATH"):
        profile_path = Path(os.environ["SEARCH_PROFILE_PATH"])
    elif DEFAULT_PROFILE_PATH.exists():
        profile_path = DEFAULT_PROFILE_PATH
    else:
        profile_path = EXAMPLE_PROFILE_PATH

    if not profile_path.exists():
        raise FileNotFoundError(f"Search profile not found: {profile_path}")

    raw: dict[str, Any] = yaml.safe_load(profile_path.read_text(encoding="utf-8")) or {}
    return SearchProfile.model_validate(raw)


def get_database_url() -> str:
    """Read DATABASE_URL from the environment."""
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Set it to your Supabase Postgres pooler connection string."
        )
    return url
