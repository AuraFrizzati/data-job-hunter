from datetime import UTC, datetime

from job_hunter.digest import build_digest_content


def test_build_digest_content() -> None:
    new_jobs = [
        {
            "source": "nhs_jobs",
            "title": "Principal Bioinformatician",
            "employer": "Public Health Wales",
            "location": "Cardiff",
            "salary_text": "£50,129 to £57,365",
            "url": "https://www.jobs.nhs.uk/candidate/jobadvert/123",
            "closing_at": datetime(2027, 1, 10, tzinfo=UTC),
        }
    ]
    subject, text_body, html_body = build_digest_content(new_jobs, closing_soon=[], lookback_days=7)

    assert "1 new role(s)" in subject
    assert "Principal Bioinformatician" in text_body
    assert "Public Health Wales" in html_body
    assert "https://www.jobs.nhs.uk/candidate/jobadvert/123" in html_body
