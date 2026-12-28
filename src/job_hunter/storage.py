"""Supabase PostgreSQL storage layer using psycopg v3."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
from psycopg.rows import dict_row

from job_hunter.models import JobPosting


class JobRepository:
    """Repository for reading, upserting, and pruning jobs in Supabase PostgreSQL."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def _connect(self) -> psycopg.Connection[dict[str, Any]]:
        return psycopg.connect(self.database_url, row_factory=dict_row)

    def start_run(self, source: str) -> int:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO scrape_runs (source, status) VALUES (%s, 'running') RETURNING id",
                (source,),
            )
            row = cur.fetchone()
            return int(row["id"]) if row else 0

    def finish_run(
        self,
        run_id: int,
        status: str,
        jobs_found: int = 0,
        jobs_upserted: int = 0,
        jobs_pruned: int = 0,
        error_message: str | None = None,
    ) -> None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE scrape_runs
                SET finished_at = NOW(),
                    status = %s,
                    jobs_found = %s,
                    jobs_upserted = %s,
                    jobs_pruned = %s,
                    error_message = %s
                WHERE id = %s
                """,
                (status, jobs_found, jobs_upserted, jobs_pruned, error_message, run_id),
            )

    def upsert_jobs(self, jobs: list[JobPosting]) -> int:
        """Idempotently upsert jobs on (source, external_id), preserving first_seen_at."""
        if not jobs:
            return 0
        sql = """
            INSERT INTO jobs (
                source, external_id, url, title, employer, location,
                salary_text, salary_min, salary_max, grade_or_band,
                contract_type, working_pattern, description, matched_terms,
                posted_at, closing_at, raw_hash, last_seen_at
            )
            VALUES (
                %(source)s, %(external_id)s, %(url)s, %(title)s, %(employer)s, %(location)s,
                %(salary_text)s, %(salary_min)s, %(salary_max)s, %(grade_or_band)s,
                %(contract_type)s, %(working_pattern)s, %(description)s, %(matched_terms)s,
                %(posted_at)s, %(closing_at)s, %(raw_hash)s, NOW()
            )
            ON CONFLICT (source, external_id) DO UPDATE SET
                url = EXCLUDED.url,
                title = EXCLUDED.title,
                employer = EXCLUDED.employer,
                location = EXCLUDED.location,
                salary_text = EXCLUDED.salary_text,
                salary_min = EXCLUDED.salary_min,
                salary_max = EXCLUDED.salary_max,
                grade_or_band = EXCLUDED.grade_or_band,
                contract_type = EXCLUDED.contract_type,
                working_pattern = EXCLUDED.working_pattern,
                description = EXCLUDED.description,
                matched_terms = EXCLUDED.matched_terms,
                posted_at = COALESCE(EXCLUDED.posted_at, jobs.posted_at),
                closing_at = EXCLUDED.closing_at,
                raw_hash = EXCLUDED.raw_hash,
                last_seen_at = NOW()
        """
        rows = [{**job.model_dump(), "raw_hash": job.compute_hash()} for job in jobs]
        with self._connect() as conn, conn.cursor() as cur:
            cur.executemany(sql, rows)
            return len(rows)

    def prune_old_jobs(self, retention_days: int = 30) -> int:
        """Delete jobs not seen within the rolling retention window."""
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM jobs WHERE last_seen_at < %s", (cutoff,))
            return cur.rowcount

    def list_new_jobs(
        self,
        since_days: int = 1,
        source: str | None = None,
        limit: int = 20,
        include_closed: bool = False,
    ) -> list[dict[str, Any]]:
        cutoff = datetime.now(UTC) - timedelta(days=since_days)
        params: list[Any] = [cutoff]
        clauses = ["first_seen_at >= %s"]
        if not include_closed:
            clauses.append("(closing_at IS NULL OR closing_at >= NOW())")
        if source:
            clauses.append("source = %s")
            params.append(source)
        where = f"WHERE {' AND '.join(clauses)}"
        params.append(limit)
        query = f"""
            SELECT source, external_id, title, employer, location, salary_text,
                   salary_min, salary_max, grade_or_band, contract_type,
                   working_pattern, matched_terms, url, posted_at, closing_at,
                   first_seen_at, last_seen_at
            FROM jobs
            {where}
            ORDER BY first_seen_at DESC
            LIMIT %s
        """
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(query, params)
            return list(cur.fetchall())

    def list_closing_soon(self, within_days: int = 7, limit: int = 20) -> list[dict[str, Any]]:
        now = datetime.now(UTC)
        cutoff = now + timedelta(days=within_days)
        query = """
            SELECT source, external_id, title, employer, location, salary_text,
                   grade_or_band, url, closing_at
            FROM jobs
            WHERE closing_at >= %s AND closing_at <= %s
            ORDER BY closing_at ASC
            LIMIT %s
        """
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(query, (now, cutoff, limit))
            return list(cur.fetchall())

    def search_jobs(
        self,
        query: str | None = None,
        source: str | None = None,
        min_salary: int | None = None,
        location: str | None = None,
        limit: int = 20,
        include_closed: bool = False,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []

        if not include_closed:
            clauses.append("(closing_at IS NULL OR closing_at >= NOW())")
        if query:
            clauses.append("search_vector @@ plainto_tsquery('english', %s)")
            params.append(query)
        if source:
            clauses.append("source = %s")
            params.append(source)
        if min_salary is not None:
            clauses.append("(salary_max >= %s OR salary_min >= %s)")
            params.extend([min_salary, min_salary])
        if location:
            clauses.append("(location ILIKE %s OR working_pattern ILIKE %s)")
            like = f"%{location}%"
            params.extend([like, like])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        sql = f"""
            SELECT source, external_id, title, employer, location, salary_text,
                   salary_min, salary_max, grade_or_band, contract_type,
                   working_pattern, matched_terms, url, posted_at, closing_at,
                   first_seen_at, last_seen_at
            FROM jobs
            {where}
            ORDER BY first_seen_at DESC, closing_at ASC NULLS LAST
            LIMIT %s
        """
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return list(cur.fetchall())

    def get_job_details(self, source: str, external_id: str) -> dict[str, Any] | None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT source, external_id, title, employer, location, salary_text,
                       salary_min, salary_max, grade_or_band, contract_type,
                       working_pattern, description, matched_terms, url,
                       posted_at, closing_at, first_seen_at, last_seen_at
                FROM jobs
                WHERE source = %s AND external_id = %s
                """,
                (source, external_id),
            )
            return cur.fetchone()

    def get_summary(self, days: int = 1, include_closed: bool = False) -> dict[str, Any]:
        cutoff = datetime.now(UTC) - timedelta(days=days)
        active_clause = "" if include_closed else "WHERE (closing_at IS NULL OR closing_at >= NOW())"
        employer_clause = (
            "WHERE employer IS NOT NULL"
            if include_closed
            else "WHERE employer IS NOT NULL AND (closing_at IS NULL OR closing_at >= NOW())"
        )
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT source,
                       COUNT(*) AS total_active,
                       COUNT(*) FILTER (WHERE first_seen_at >= %s) AS new_recently
                FROM jobs
                {active_clause}
                GROUP BY source
                """,
                (cutoff,),
            )
            by_source = list(cur.fetchall())
            cur.execute(
                f"""
                SELECT employer, COUNT(*) AS count
                FROM jobs
                {employer_clause}
                GROUP BY employer
                ORDER BY count DESC
                LIMIT 5
                """
            )
            top_employers = list(cur.fetchall())
        closing_soon = self.list_closing_soon(within_days=7, limit=10)
        return {
            "window_days": days,
            "by_source": by_source,
            "top_employers": top_employers,
            "closing_soon": closing_soon,
        }
