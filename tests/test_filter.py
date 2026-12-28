from job_hunter.config import load_profile
from job_hunter.filter import filter_jobs
from job_hunter.models import JobPosting


def test_filter_keeps_cardiff_band7_bioinformatician() -> None:
    profile = load_profile("config/search_profiles.yaml")
    job = JobPosting(
        source="nhs_jobs",
        external_id="1",
        url="https://example.com/1",
        title="Principal Bioinformatician",
        location="Cardiff CF10 4BZ",
        salary_text="£50,129 to £57,365 a year",
        salary_min=50129,
        salary_max=57365,
        grade_or_band="Band 7",
    )
    kept = filter_jobs([job], profile)
    assert len(kept) == 1
    assert "bioinformatician" in kept[0].matched_terms


def test_filter_rejects_distant_hybrid_and_flexible_roles() -> None:
    profile = load_profile("config/search_profiles.yaml")
    london_hybrid = JobPosting(
        source="civil_service",
        external_id="2",
        url="https://example.com/2",
        title="Lead Data Engineer",
        location="London",
        working_pattern="Full-time, Hybrid",
        salary_min=61000,
        salary_max=67000,
        grade_or_band="Grade 7",
    )
    london_flexible = JobPosting(
        source="nhs_jobs",
        external_id="2b",
        url="https://example.com/2b",
        title="Principal Data Analyst",
        location="London SW1",
        working_pattern="Full-time, Flexible working",
        description="We offer flexible working arrangements.",
        salary_min=55000,
        salary_max=62000,
        grade_or_band="Band 7",
    )
    assert filter_jobs([london_hybrid, london_flexible], profile) == []


def test_filter_keeps_distant_remote_and_cardiff_hybrid() -> None:
    profile = load_profile("config/search_profiles.yaml")
    london_remote = JobPosting(
        source="civil_service",
        external_id="2c",
        url="https://example.com/2c",
        title="Lead Data Engineer",
        location="London",
        working_pattern="Full-time, Remote",
        salary_min=61000,
        salary_max=67000,
        grade_or_band="Grade 7",
    )
    cardiff_hybrid = JobPosting(
        source="nhs_jobs",
        external_id="2d",
        url="https://example.com/2d",
        title="Senior Data Scientist",
        location="Cardiff CF10 4BZ",
        working_pattern="Full-time, Hybrid",
        salary_min=52000,
        salary_max=58000,
        grade_or_band="Band 7",
    )
    kept = filter_jobs([london_remote, cardiff_hybrid], profile)
    assert {j.external_id for j in kept} == {"2c", "2d"}


def test_filter_rejects_low_salary_and_excluded_title() -> None:
    profile = load_profile("config/search_profiles.yaml")
    low_pay = JobPosting(
        source="nhs_jobs",
        external_id="3",
        url="https://example.com/3",
        title="Junior Data Analyst",
        location="Cardiff CF10",
        salary_min=28000,
        salary_max=32000,
        grade_or_band="Band 4",
    )
    excluded = JobPosting(
        source="nhs_jobs",
        external_id="4",
        url="https://example.com/4",
        title="Data Analyst Apprentice",
        location="Cardiff CF10",
        salary_min=52000,
        salary_max=55000,
    )
    far_onsite = JobPosting(
        source="nhs_jobs",
        external_id="5",
        url="https://example.com/5",
        title="Senior Data Scientist",
        location="Newcastle NE1 4LP",
        working_pattern="Full-time, On-site",
        salary_min=55000,
        salary_max=60000,
    )
    assert filter_jobs([low_pay, excluded, far_onsite], profile) == []


def test_filter_allows_civil_service_seo_overlap() -> None:
    profile = load_profile("config/search_profiles.yaml")
    seo_job = JobPosting(
        source="civil_service",
        external_id="6",
        url="https://example.com/6",
        title="Senior Data Analyst",
        location="Newport NP10 8XG",
        salary_min=45000,
        salary_max=49500,
        grade_or_band="SEO",
    )
    assert len(filter_jobs([seo_job], profile)) == 1
