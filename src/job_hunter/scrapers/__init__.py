"""Job board scrapers package."""

from job_hunter.scrapers.civil_service import CivilServiceScraper
from job_hunter.scrapers.nhs_jobs import NHSJobsScraper

__all__ = ["CivilServiceScraper", "NHSJobsScraper"]
