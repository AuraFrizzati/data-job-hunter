# Plan: Data Job Hunter (Issue #1)

> **Issue:** [#1 — Create plan for a job webscraper for data professional positions](https://github.com/AuraFrizzati/data-job-hunter/issues/1)  
> **Repository:** `AuraFrizzati/data-job-hunter`

## Goal Description

Build a **free, cloud-hosted Python pipeline** that runs **once a day** to collect data professional job postings from **NHS Jobs** and **UK Civil Service Jobs**, stores a **rolling 30-day window** in **Supabase (PostgreSQL)**, exposes them via:

1. A **filterable web app interface** (keywords, pay/salary, job title, grade/band, location, source, closing date),
2. A **remote MCP server** (for Gemini app and future AI clients), and
3. An optional **weekly email digest** summarizing available roles.

---

## Architecture Overview

```mermaid
flowchart LR
    subgraph Sources["UK Public Sector Job Boards"]
        NHS["NHS Jobs\n(jobs.nhs.uk)"]
        CS["UK Civil Service Jobs\n(civilservicejobs.service.gov.uk)"]
    end

    subgraph GHA["GitHub Actions (Free Cron)"]
        Scraper["Daily Scraper\nPython (07:00 UTC)\nFetch, Filter, Dedupe, Cleanup"]
        Digest["Weekly Email Digest\nPython (Mon 08:00 UTC)\nOptional"]
    end

    subgraph DB["Storage (30-Day Rolling)"]
        Supa["Supabase PostgreSQL\n(Free Tier + RLS + FTS)"]
    end

    subgraph Web["Web App Interface"]
        UI["Static Web App\n(Vite + React + Tailwind)\nGitHub Pages / Vercel"]
    end

    subgraph MCP["Remote MCP Server"]
        Server["FastMCP\n(Streamable HTTP + OAuth)\nFastMCP Gateway / Cloud Run"]
    end

    subgraph Consumers["User & AI Clients"]
        Browser["Browser\n(Filter, Search & Browse)"]
        Gemini["Gemini App\n(Custom MCP Connector)"]
        Other["Other MCP Clients\n(Gemini CLI, Claude, etc.)"]
        Email["Email Inbox\n(Resend / Gmail SMTP)"]
    end

    NHS --> Scraper
    CS --> Scraper
    Scraper -->|"Upsert + prune >30d"| Supa
    Digest -->|"Query last 7d / closing soon"| Supa
    Digest --> Email
    UI -->|"Public anon key\n(RLS SELECT-only)"| Supa
    Browser --> UI
    Server -->|"Read-only queries"| Supa
    Gemini --> Server
    Other --> Server
```

---

## Storage Evaluation: Supabase (Confirmed)

For two UK public-sector job boards filtered to data roles over a 30-day rolling window, total data volume is small (typically **200–2,000 rows, < 10 MB**). **Supabase (PostgreSQL)** is confirmed as the storage layer because it cleanly serves the daily scraper, the remote MCP server, and the browser-based web app (via its built-in REST API + Row Level Security).

| Option | Cost | Pros | Cons | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Supabase (PostgreSQL)** | Free (500 MB DB) | Real SQL + indexing + full-text search; built-in REST API & Row Level Security (RLS) for direct browser queries from the web app; clean decoupling between GitHub Actions writer and MCP reader; easy 30-day cleanup query. | Free projects pause after 7 days of low activity (mitigated by the daily cron job writing every day). | **Selected** |
| **Neon (Serverless Postgres)** | Free (0.5 GB) | Instant auto-wake from sleep; Postgres compatible. | No built-in REST/RLS client API for a static frontend (would require an extra backend API layer). | Alternative |
| **GitHub Repo (JSON / SQLite)** | Free | Zero external accounts or DB secrets. | Noisy daily git commits; awkward for an always-on remote MCP server or dynamic querying. | Not chosen |
| **Turso (Hosted SQLite / libSQL)** | Free | Edge-hosted SQLite over HTTP; no 7-day pause. | Less common tooling than Postgres; extra vendor to learn. | Not chosen |

> [!NOTE]
> **Keeping Supabase Free Tier active:** Your daily GitHub Actions job writes to the database every 24 hours, which keeps a Supabase Free Tier project active past the 7-day inactivity rule. To be extra safe against pauses (e.g., if a scraper breaks silently for a week), the daily workflow should report failures via GitHub Actions email notifications and include a simple health/heartbeat check.

---

## User Review Required

> [!IMPORTANT]
> **Decisions confirmed:**
> - **Database:** **Supabase (PostgreSQL)** free tier, with RLS enabled for safe read-only web app access.
> - **Web App:** Include a filterable job browser UI in the plan.
>
> **Remaining decisions before implementation begins:**
> 1. **Web app stack & host:** Prefer **Vite + React + Tailwind on GitHub Pages** (free, zero extra accounts, instant load, uses `@supabase/supabase-js` directly), **Vercel / Cloudflare Pages**, or **Streamlit Community Cloud** (100% Python, simpler to edit, sleeps when idle)?
> 2. **MCP hosting:** Prefer **FastMCP Gateway** (free personal tier, built-in OAuth, zero Docker/GCP billing setup) or **Google Cloud Run** (generous free tier, requires a GCP billing account attached)?
> 3. **Gemini app custom MCP support:** Custom remote MCP connectors in the Gemini web app (`Customize → Connectors` / `Settings → Connected Apps`) require an HTTPS Streamable HTTP server (usually with OAuth). Availability can vary by account tier and region. Confirm whether you want to target Gemini web app directly, Gemini CLI, or both.
> 4. **Target keywords & filters:** Confirm the exact data role keywords, locations (UK-wide vs remote/hybrid/specific cities), and salary/grade/band filters to narrow the scrape.
> 5. **Optional email digest:** Decide whether to include weekly email alerts in the MVP or defer to a later milestone (and preferred provider: **Resend** vs **Gmail SMTP**).

---

## Open Questions

> [!WARNING]
> **Site-specific scraping verification needed in Phase 1:**
> - **UK Civil Service Jobs** URLs in the prompt contain a session token (`SID=...`). We will verify how `civilservicejobs.service.gov.uk` handles fresh unauthenticated search requests, cookies, pagination, and `robots.txt` before locking in `httpx` + `BeautifulSoup` vs `Playwright`.
> - **NHS Jobs** (`jobs.nhs.uk/candidate/search/results`) renders structured HTML results with query params (`keyword`, `sort=publicationDateDesc`, `page=N`, `language=en`). We will check `robots.txt`, rate limits, and whether detail pages are needed for full descriptions/skills.

---

## Proposed Changes

### Repository Structure

Planned layout for `AuraFrizzati/data-job-hunter`:

```text
data-job-hunter/
├── .github/
│   └── workflows/
│       ├── daily_scrape.yml       # Scheduled daily at 07:00 UTC
│       ├── deploy_web.yml         # Build & deploy static web app to GitHub Pages
│       └── weekly_digest.yml      # Optional: Scheduled Mon 08:00 UTC
├── config/
│   └── search_profiles.yaml       # Keywords, locations, bands/grades, retention days
├── db/
│   └── migrations/
│       └── 001_init.sql           # Postgres schema, FTS index, RLS read-only policy
├── src/
│   └── job_hunter/
│       ├── __init__.py
│       ├── models.py              # Pydantic JobPosting & ScrapeRun models
│       ├── config.py              # YAML + env var settings loader
│       ├── storage.py             # Postgres repository (upsert, query, prune >30d)
│       ├── scrapers/
│       │   ├── __init__.py
│       │   ├── base.py            # BaseScraper protocol + polite HTTP client
│       │   ├── nhs_jobs.py        # NHS Jobs parser
│       │   └── civil_service.py   # UK Civil Service Jobs parser
│       ├── filter.py              # Keyword inclusion/exclusion & relevance scoring
│       ├── digest.py              # Optional weekly HTML/text email builder + sender
│       ├── cli.py                 # Entrypoint: scrape, prune, digest
│       └── mcp_server.py          # FastMCP server (Streamable HTTP + stdio)
├── web/                           # Filterable job browser web app
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── main.tsx
│       ├── App.tsx                # Layout, filter sidebar, results grid
│       ├── lib/supabase.ts        # Supabase client (anon key, SELECT-only)
│       ├── types/job.ts           # TypeScript Job type matching DB schema
│       └── components/
│           ├── FilterBar.tsx      # Search, source, salary, band, location, date filters
│           ├── JobCard.tsx        # Summary card with badges & closing countdown
│           ├── JobDetailDrawer.tsx# Full description & direct Apply link
│           └── StatsHeader.tsx    # Active count, new today, closing soon
├── tests/
│   ├── fixtures/                  # Saved HTML snapshots for offline parser tests
│   ├── test_nhs_parser.py
│   ├── test_civil_service_parser.py
│   ├── test_filter.py
│   └── test_storage.py
├── pyproject.toml                 # Dependencies (uv/pip), ruff, pytest config
└── README.md                      # Setup guide (Supabase, GitHub Secrets, Web App, MCP)
```

---

### Component 1: Database Schema (`db/migrations/001_init.sql`)

Single normalized table for jobs plus a lightweight `scrape_runs` table for observability and debugging.

#### [NEW] [001_init.sql](file:///home/antigravity/AuraFrizzati/data-job-hunter/db/migrations/001_init.sql)

```sql
CREATE TABLE IF NOT EXISTS jobs (
    id              BIGSERIAL PRIMARY KEY,
    source          TEXT NOT NULL CHECK (source IN ('nhs_jobs', 'civil_service')),
    external_id     TEXT NOT NULL,
    url             TEXT NOT NULL,
    title           TEXT NOT NULL,
    employer        TEXT,                  -- NHS Trust or Civil Service Department
    location        TEXT,
    salary_text     TEXT,
    salary_min      INTEGER,
    salary_max      INTEGER,
    grade_or_band   TEXT,                  -- e.g. 'Band 7', 'SEO', 'Grade 7'
    contract_type   TEXT,                  -- Permanent, Fixed-term, etc.
    working_pattern TEXT,                  -- Full-time, Part-time, Hybrid, Remote
    description     TEXT,                  -- Summary / snippet (or full text)
    matched_terms   TEXT[] NOT NULL DEFAULT '{}',
    posted_at       TIMESTAMPTZ,
    closing_at      TIMESTAMPTZ,
    first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    raw_hash        TEXT,                  -- Detect meaningful updates
    UNIQUE (source, external_id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_last_seen_at ON jobs (last_seen_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_closing_at   ON jobs (closing_at ASC);
CREATE INDEX IF NOT EXISTS idx_jobs_source       ON jobs (source);

CREATE TABLE IF NOT EXISTS scrape_runs (
    id              BIGSERIAL PRIMARY KEY,
    source          TEXT NOT NULL,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at     TIMESTAMPTZ,
    status          TEXT NOT NULL CHECK (status IN ('running', 'success', 'error')),
    jobs_found      INTEGER NOT NULL DEFAULT 0,
    jobs_upserted   INTEGER NOT NULL DEFAULT 0,
    jobs_pruned     INTEGER NOT NULL DEFAULT 0,
    error_message   TEXT
);
```

**30-day rolling retention rule** (run at the end of every daily scrape):
```sql
DELETE FROM jobs
WHERE last_seen_at < NOW() - INTERVAL '30 days';
```
*(Optionally also retain `scrape_runs` for 90 days and prune older logs.)*

---

### Component 2: Scraper Engine & Data Models

- **`pydantic`** models (`JobPosting`, `ScrapeResult`) to validate and normalize fields across both job boards.
- **`httpx`** with explicit `User-Agent`, request timeouts, exponential backoff (`tenacity`), and polite per-request delays (1–2 seconds between pages) so we are good citizens to UK public-sector sites.
- **Playwright fallback (only if needed)**: Keep dependencies lightweight (`httpx` + `beautifulsoup4` + `lxml`) unless `civilservicejobs.service.gov.uk` strictly requires JS rendering.
- **Deduplication**: Deterministic `(source, external_id)` key (NHS vacancy ID / Civil Service `jcode`) so re-scraping updates `last_seen_at` and preserves `first_seen_at` (allowing us to accurately tell the user *"what's new today"*).

#### [NEW] `config/search_profiles.yaml` (Example)
```yaml
retention_days: 30
keywords:
  - "data engineer"
  - "data analyst"
  - "data scientist"
  - "analytics engineer"
  - "business intelligence"
  - "BI developer"
  - "machine learning"
  - "information analyst"   # Common NHS title for data roles
exclude_title_terms:
  - "clinical coder"
  - "receptionist"
```

---

### Component 3: Daily Cloud Automation (GitHub Actions)

#### [NEW] `.github/workflows/daily_scrape.yml`
- Runs on `schedule: cron: '0 7 * * *'` (daily at 07:00 UTC) plus `workflow_dispatch` for manual runs.
- Uses Python 3.12 + cached dependencies (`uv` or `pip`).
- Injects `DATABASE_URL` (Supabase Postgres connection string via pooler/IPv4) from GitHub Repository Secrets.
- Executes:
  1. `job-hunter scrape --source all`
  2. `job-hunter prune --days 30`
- Relies on GitHub's native failed-workflow email notifications if a site layout changes or a request fails.

> [!TIP]
> **IPv4 compatibility:** GitHub Actions runners may not support IPv6 direct connections to Supabase. Use Supabase's **Transaction/Session Pooler connection string** (`*.pooler.supabase.com:6543` or `:5432`) in `DATABASE_URL`.

---

### Component 4: Remote MCP Server (`src/job_hunter/mcp_server.py`)

Built with **`fastmcp`**, exposing both `stdio` (for local testing / Gemini CLI / Claude Desktop) and **Streamable HTTP** (for remote Gemini web app & cloud hosting).

| MCP Tool | Parameters | Returns |
| :--- | :--- | :--- |
| `get_daily_summary` | `days: int = 1` | Counts of new & active jobs by source, top employers, and roles closing soon. |
| `list_new_jobs` | `since_days: int = 1, source: str \| None = None, limit: int = 20` | Jobs where `first_seen_at >= now - since_days`. |
| `search_jobs` | `query: str, source: str \| None = None, min_salary: int \| None = None, location: str \| None = None, limit: int = 20` | Filtered jobs matching keywords/salary/location, ordered by closing date or recency. |
| `get_job_details` | `source: str, external_id: str` | Full stored record including description, salary band, contract, and direct application URL. |

**Hosting options (Free Tier):**
1. **FastMCP Gateway (recommended for simplicity):** Managed hosting by Prefect with a free personal tier, HTTPS URL (`*.fastmcp.app/mcp`), and built-in OAuth compatible with remote MCP clients.
2. **Google Cloud Run (alternative):** Containerized Streamable HTTP endpoint using the monthly free tier (requires a GCP billing account even if usage stays at £0).

---

### Component 5: Optional Weekly Email Digest (`src/job_hunter/digest.py`)

- Triggered via `.github/workflows/weekly_digest.yml` (e.g. Mondays at `08:00 UTC`).
- Queries Postgres for:
  - New postings added in the last 7 days
  - Active roles closing within the next 7 days
  - Counts by source and matched keyword
- Renders a clean HTML + plain-text email with direct application links.
- Delivery provider (env-configurable):
  - **Resend API** (free tier: 100 emails/day, simple HTTP API key stored in GitHub Secrets), or
  - **Gmail SMTP** (free using a Google App Password).

---

## Phased Implementation Roadmap

1. **Phase 1 — Discovery & Schema:** Inspect `robots.txt` and sample HTML from both job boards; capture fixture HTML files; finalize `001_init.sql` and `config/search_profiles.yaml`.
2. **Phase 2 — Core Scraper & Tests:** Implement `models.py`, `nhs_jobs.py`, `civil_service.py`, `filter.py`, and offline `pytest` unit tests using saved fixtures.
3. **Phase 3 — Storage & Daily Automation:** Wire up Supabase PostgreSQL (`storage.py`), CLI (`cli.py`), and `.github/workflows/daily_scrape.yml`. Run end-to-end manually via `workflow_dispatch`.
4. **Phase 4 — MCP Server:** Implement `mcp_server.py` with `FastMCP`, test locally via `stdio`/HTTP, deploy to FastMCP Gateway (or Cloud Run), and connect to Gemini app / Gemini CLI.
5. **Phase 5 — Weekly Email Digest (Optional):** Implement `digest.py` and `.github/workflows/weekly_digest.yml`, verify test email delivery.

---

## Verification Plan

### Automated Tests
- Run unit tests against saved HTML fixtures (no live network calls in CI):
  ```bash
  pytest -v
  ```
- Lint & format checks:
  ```bash
  ruff check src tests
  ```
- Local dry-run of scrapers without writing to DB:
  ```bash
  job-hunter scrape --dry-run --limit 5
  ```
- MCP server smoke test (local inspector / tool invocation):
  ```bash
  fastmcp dev src/job_hunter/mcp_server.py
  ```

### Manual Verification
1. Confirm `jobs` and `scrape_runs` tables populate in Supabase after running `daily_scrape.yml` via `workflow_dispatch`.
2. Trigger a second scrape immediately to verify idempotency (no duplicate rows created; `last_seen_at` updated, `first_seen_at` preserved).
3. Insert a synthetic row with `last_seen_at = NOW() - INTERVAL '31 days'`, run `job-hunter prune --days 30`, and confirm it is deleted.
4. Connect the deployed MCP URL in Gemini (or Gemini CLI) and ask: *"What new data jobs were posted today on NHS Jobs and Civil Service Jobs?"*
5. *(If enabled)* Trigger `weekly_digest.yml` manually and verify the email formatting and links.

---

## Security & Good-Citizenship Notes

- **Secrets:** Never commit `DATABASE_URL`, email API keys, or MCP OAuth secrets; store them in GitHub Secrets and host env vars (`.env` in `.gitignore`).
- **Least privilege:** Give the MCP server a **read-only** Postgres role (`SELECT` only on `jobs` and `scrape_runs`) while the scraper uses a write-scoped credential.
- **Polite scraping:** Respect `robots.txt`, keep request rates low (1–2s delay), only fetch public search/listing pages, and never attempt to bypass logins or bot protections.
