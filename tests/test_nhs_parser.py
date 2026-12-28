from pathlib import Path

from job_hunter.scrapers.nhs_jobs import parse_nhs_results_html


def test_parse_nhs_results_html() -> None:
    html = Path("tests/fixtures/nhs_results.html").read_text(encoding="utf-8")
    jobs = parse_nhs_results_html(html)

    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "nhs_jobs"
    assert job.external_id == "999-DATA-001"
    assert job.title == "Principal Bioinformatician"
    assert job.employer == "Public Health Wales NHS Trust"
    assert job.location == "Cardiff CF10 4BZ"
    assert job.salary_min == 50129
    assert job.salary_max == 57365
    assert job.grade_or_band == "Band 7"
    assert job.contract_type == "Permanent"
    assert job.working_pattern == "Full time, Hybrid"
    assert job.closing_at is not None
