"""Command-line interface for Data Job Hunter."""

from __future__ import annotations

import argparse
import logging
import sys

from job_hunter.config import get_database_url, load_profile
from job_hunter.digest import build_digest_content, send_digest_email
from job_hunter.filter import filter_jobs
from job_hunter.scrapers import CivilServiceScraper, NHSJobsScraper
from job_hunter.storage import JobRepository

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def _cmd_scrape(args: argparse.Namespace) -> int:
    profile = load_profile(args.profile)
    scrapers = []
    if args.source in ("all", "nhs_jobs"):
        scrapers.append(NHSJobsScraper(profile.sources.nhs_jobs, profile.http))
    if args.source in ("all", "civil_service"):
        scrapers.append(CivilServiceScraper(profile.sources.civil_service, profile.http))

    repo = None if args.dry_run else JobRepository(get_database_url())
    exit_code = 0

    for scraper in scrapers:
        run_id = repo.start_run(scraper.source) if repo else 0
        try:
            raw_jobs = scraper.scrape()
            kept_jobs = filter_jobs(raw_jobs, profile)
            if args.limit:
                kept_jobs = kept_jobs[: args.limit]

            logger.info(
                "%s: found=%d kept=%d (dry_run=%s)",
                scraper.source,
                len(raw_jobs),
                len(kept_jobs),
                args.dry_run,
            )

            if args.dry_run:
                for job in kept_jobs:
                    print(
                        f"[{job.source}] {job.title} | {job.employer or 'N/A'} | "
                        f"{job.location or 'N/A'} | {job.salary_text or 'N/A'} | {job.url}"
                    )
            elif repo:
                upserted = repo.upsert_jobs(kept_jobs)
                pruned = repo.prune_old_jobs(profile.retention_days)
                repo.finish_run(
                    run_id=run_id,
                    status="success",
                    jobs_found=len(raw_jobs),
                    jobs_upserted=upserted,
                    jobs_pruned=pruned,
                )
        except Exception as exc:
            exit_code = 1
            logger.exception("Scraper failed for %s: %s", scraper.source, exc)
            if repo and run_id:
                repo.finish_run(run_id=run_id, status="error", error_message=str(exc))

    return exit_code


def _cmd_prune(args: argparse.Namespace) -> int:
    profile = load_profile(args.profile)
    days = args.days if args.days is not None else profile.retention_days
    repo = JobRepository(get_database_url())
    pruned = repo.prune_old_jobs(retention_days=days)
    logger.info("Pruned %d job(s) older than %d days.", pruned, days)
    return 0


def _cmd_digest(args: argparse.Namespace) -> int:
    profile = load_profile(args.profile)
    repo = JobRepository(get_database_url())
    lookback = args.days if args.days is not None else profile.digest.lookback_days
    new_jobs = repo.list_new_jobs(since_days=lookback, limit=profile.digest.max_jobs)
    closing_soon = repo.list_closing_soon(within_days=profile.digest.closing_soon_days, limit=15)
    subject, text_body, html_body = build_digest_content(
        new_jobs, closing_soon, lookback_days=lookback
    )

    if args.dry_run:
        print(f"Subject: {subject}\n\n{text_body}")
        return 0

    provider = send_digest_email(subject, text_body, html_body)
    logger.info(
        "Sent weekly digest via %s (%d new, %d closing soon).",
        provider,
        len(new_jobs),
        len(closing_soon),
    )
    return 0


def _cmd_mcp(args: argparse.Namespace) -> int:
    from job_hunter.mcp_server import run_server

    run_server(transport=args.transport)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="job-hunter", description="UK public-sector data job hunter"
    )
    parser.add_argument("--profile", default=None, help="Path to YAML search profile")
    sub = parser.add_subparsers(dest="command", required=True)

    scrape = sub.add_parser("scrape", help="Run job scrapers and upsert matches to Supabase")
    scrape.add_argument("--source", choices=["all", "nhs_jobs", "civil_service"], default="all")
    scrape.add_argument(
        "--dry-run", action="store_true", help="Print matches without writing to DB"
    )
    scrape.add_argument(
        "--limit", type=int, default=None, help="Limit number of kept jobs per source"
    )
    scrape.set_defaults(func=_cmd_scrape)

    prune = sub.add_parser("prune", help="Delete jobs not seen within the retention window")
    prune.add_argument("--days", type=int, default=None, help="Retention window in days")
    prune.set_defaults(func=_cmd_prune)

    digest = sub.add_parser("digest", help="Build and send the weekly summary email")
    digest.add_argument("--days", type=int, default=None, help="Lookback window in days")
    digest.add_argument("--dry-run", action="store_true", help="Print email instead of sending")
    digest.set_defaults(func=_cmd_digest)

    mcp_cmd = sub.add_parser("mcp", help="Run the FastMCP server")
    mcp_cmd.add_argument(
        "--transport", choices=["streamable-http", "stdio"], default="streamable-http"
    )
    mcp_cmd.set_defaults(func=_cmd_mcp)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
