"""FastMCP server exposing Data Job Hunter tools for Gemini app via FastMCP Gateway."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from fastmcp import FastMCP

from job_hunter.config import get_database_url
from job_hunter.storage import JobRepository

mcp = FastMCP(
    name="data-job-hunter",
    instructions=(
        "Query UK public-sector data roles (NHS Jobs and UK Civil Service Jobs) "
        "stored in Supabase with a 30-day rolling retention window."
    ),
)


def _serialize(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize(v) for v in obj]
    return obj


def _repo() -> JobRepository:
    return JobRepository(get_database_url())


@mcp.tool()
def get_daily_summary(days: int = 1, include_closed: bool = False) -> dict[str, Any]:
    """Return counts of active and newly found jobs by source, top employers, and roles closing soon."""
    return _serialize(_repo().get_summary(days=max(1, min(days, 30)), include_closed=include_closed))


@mcp.tool()
def list_new_jobs(
    since_days: int = 1,
    source: str | None = None,
    limit: int = 20,
    include_closed: bool = False,
) -> list[dict[str, Any]]:
    """List jobs first discovered within the last `since_days` days."""
    return _serialize(
        _repo().list_new_jobs(
            since_days=max(1, min(since_days, 30)),
            source=source,
            limit=max(1, min(limit, 50)),
            include_closed=include_closed,
        )
    )


@mcp.tool()
def search_jobs(
    query: str | None = None,
    source: str | None = None,
    min_salary: int | None = None,
    location: str | None = None,
    limit: int = 20,
    include_closed: bool = False,
) -> list[dict[str, Any]]:
    """Search active jobs by keyword, source ('nhs_jobs' or 'civil_service'), minimum salary, or location."""
    return _serialize(
        _repo().search_jobs(
            query=query,
            source=source,
            min_salary=min_salary,
            location=location,
            limit=max(1, min(limit, 50)),
            include_closed=include_closed,
        )
    )


@mcp.tool()
def get_job_details(source: str, external_id: str) -> dict[str, Any] | None:
    """Fetch full details for a specific job posting by source and external_id."""
    result = _repo().get_job_details(source=source, external_id=external_id)
    return _serialize(result) if result else None


def run_server(transport: str | None = None) -> None:
    """Start the FastMCP server (streamable-http for FastMCP Gateway, stdio for local dev)."""
    selected = transport or os.getenv("MCP_TRANSPORT", "streamable-http")
    if selected == "stdio":
        mcp.run(transport="stdio")
    else:
        host = os.getenv("HOST", "0.0.0.0")
        port = int(os.getenv("PORT", "8000"))
        mcp.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    run_server()
