from pathlib import Path

from job_hunter.scrapers.civil_service import parse_civil_service_results_html


def test_parse_civil_service_results_html() -> None:
    html = Path("tests/fixtures/civil_service_results.html").read_text(encoding="utf-8")
    jobs = parse_civil_service_results_html(html)

    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "civil_service"
    assert job.external_id == "2026999"
    assert job.url == "https://www.civilservicejobs.service.gov.uk/csr/jobs.cgi?jcode=2026999"
    assert job.title == "Lead Data Engineer"
    assert job.employer == "Office for National Statistics"
    assert job.location == "Newport NP10 8XG"
    assert job.salary_min == 58500
    assert job.salary_max == 65200
    assert job.grade_or_band == "Grade 7"
    assert job.closing_at is not None
