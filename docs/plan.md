# Plan: Data Job Hunter (Issue #1)

> **Issue:** [#1 — Create plan for a job webscraper for data professional positions](https://github.com/AuraFrizzati/data-job-hunter/issues/1)  
> **Repository:** `AuraFrizzati/data-job-hunter`  
> **Status:** Decisions confirmed — initial codebase scaffolded

## Goal Description

Build a **free, cloud-hosted Python pipeline** that runs **once a day** to collect data professional job postings from **NHS Jobs** and **UK Civil Service Jobs**, stores a **rolling 30-day window** in **Supabase (PostgreSQL)**, and delivers results through:

1. A **filterable web app interface** (**Vite + React + Tailwind CSS** on **GitHub Pages**),
2. A **remote MCP server** (**FastMCP** on **FastMCP Gateway**) targeting the **Gemini app**, and
3. A **weekly email digest** summarizing new and closing-soon roles (**Resend API** or **Gmail SMTP**).

All search criteria (roles, Cardiff radius / hybrid, salary floor, NHS bands, Civil Service grades, retention window) are driven by a configurable YAML template ([`config/search_profiles.yaml`](../config/search_profiles.yaml), copied from [`config/search_profiles.example.yaml`](../config/search_profiles.example.yaml)).

---

## Confirmed Decisions

| Area | Decision | Details |
| :--- | :--- | :--- |
| **Database** | **Supabase (PostgreSQL)** | Free tier (500 MB), FTS `tsvector` + GIN index, Row Level Security (RLS) `SELECT`-only for public browser reads. |
| **Web App Stack & Host** | **Vite + React + Tailwind on GitHub Pages** | Deployed automatically via `.github/workflows/deploy_web.yml`, queries Supabase directly via `@supabase/supabase-js`. |
| **MCP Server & Host** | **FastMCP on FastMCP Gateway** | Free personal tier with HTTPS Streamable HTTP URL & built-in OAuth, targeting **Gemini app** initially. |
| **Target Profile** | **Configurable YAML template** | Active profile targets `data analyst`, `data scientist`, `data engineer`, `bioinformatician` (plus related terms). |
| **Location & Working Pattern** | **Cardiff (~25-mile radius) or hybrid/remote** | Matches Cardiff/CF, Newport/NP, Bridgend, Pontypridd, Barry, Caerphilly, Penarth, Cowbridge, Cwmbran, Llantrisant, Swansea, Bristol, plus hybrid/remote roles. |
| **Salary & Grade Equivalents** | **NHS Wales Band 7+ & Civil Service equivalent** | NHS Wales Band 7 (AfC(W) 02/2026) is **£50,129 – £57,365**. UK Civil Service equivalents (departmental variance): **SEO** (~£42,000 – £50,510, included when upper range / DDaT allowance overlaps) and **Grade 7** (~£52,120 – £67,750) / **Grade 6**. |
| **Email Digest** | **Enabled (weekly)** | Supports **Resend API** (recommended, free 100/day) or **Gmail SMTP** (App Password). |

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
        Digest["Weekly Email Digest\nPython (Mon 08:00 UTC)"]
        Deploy["Deploy Web App\n(GitHub Pages)"]
    end

    subgraph DB["Storage (30-Day Rolling)"]
        Supa["Supabase PostgreSQL\n(Free Tier + RLS + FTS)"]
    end

    subgraph Web["Web App Interface"]
        UI["Vite + React + Tailwind\n(GitHub Pages)"]
    end

    subgraph MCP["Remote MCP Server"]
        Server["FastMCP\n(Streamable HTTP + OAuth)\nFastMCP Gateway"]
    end

    subgraph Consumers["User & AI Clients"]
        Browser["Browser\n(Filter, Search & Browse)"]
        Gemini["Gemini App\n(Custom MCP Connector)"]
        Email["Email Inbox\n(Resend / Gmail SMTP)"]
    end

    NHS --> Scraper
    CS --> Scraper
    Scraper -->|"Upsert + prune >30d"| Supa
    Digest -->|"Query last 7d / closing soon"| Supa
    Digest --> Email
    Deploy --> UI
    UI -->|"Public anon key\n(RLS SELECT-only)"| Supa
    Browser --> UI
    Server -->|"Read-only queries"| Supa
    Gemini --> Server
```

---

## Repository Structure

```text
data-job-hunter/
├── .github/
│   └── workflows/
│       ├── ci.yml                 # Lint, pytest, and web build on push/PR
│       ├── daily_scrape.yml       # Scheduled daily at 07:00 UTC
│       ├── deploy_web.yml         # Build & deploy Vite app to GitHub Pages
│       └── weekly_digest.yml      # Scheduled Mondays at 08:00 UTC
├── config/
│   ├── search_profiles.example.yaml  # Reusable template for any user
│   └── search_profiles.yaml          # Active Cardiff / Band 7+ / data profile
├── db/
│   └── migrations/
│       └── 001_init.sql           # Postgres schema, FTS index, RLS read-only policy
├── src/
│   └── job_hunter/
│       ├── __init__.py
│       ├── models.py              # Pydantic JobPosting & ScrapeResult models
│       ├── config.py              # YAML + env var settings loader
│       ├── filter.py              # Keyword, exclusion, Cardiff radius/hybrid, salary/band
│       ├── storage.py             # Postgres repository (upsert, query, prune >30d)
│       ├── digest.py              # Weekly HTML/text email builder + Resend/SMTP sender
│       ├── cli.py                 # Entrypoint: scrape, prune, digest, mcp
│       ├── mcp_server.py          # FastMCP server (Streamable HTTP + stdio)
│       └── scrapers/
│           ├── __init__.py
│           ├── base.py            # Polite httpx client + salary/band/date helpers
│           ├── nhs_jobs.py        # NHS Jobs HTML parser
│           └── civil_service.py   # UK Civil Service Jobs HTML parser
├── web/                           # Vite + React + Tailwind job browser
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── src/
│       ├── main.tsx
│       ├── index.css
│       ├── App.tsx
│       ├── lib/supabase.ts
│       ├── types/job.ts
│       └── components/
│           ├── FilterBar.tsx
│           ├── JobCard.tsx
│           ├── JobDetailDrawer.tsx
│           └── StatsHeader.tsx
├── tests/
│   ├── fixtures/
│   │   ├── nhs_results.html
│   │   └── civil_service_results.html
│   ├── test_filter.py
│   ├── test_nhs_parser.py
│   ├── test_civil_service_parser.py
│   └── test_digest.py
├── pyproject.toml
├── docs/plan.md
└── README.md
```

---

## Verification Checklist

1. **Automated checks:**
   - `ruff check src tests`
   - `pytest -v`
   - `npm --prefix web run build`
2. **Manual cloud setup (see `README.md`):**
   - Run `db/migrations/001_init.sql` in Supabase SQL Editor.
   - Add GitHub Secrets (`DATABASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, email secrets).
   - Enable GitHub Pages (Source: **GitHub Actions**).
   - Run `daily_scrape.yml` via `workflow_dispatch`.
   - Deploy `src/job_hunter/mcp_server.py` to **FastMCP Gateway** and add the HTTPS `/mcp` URL as a custom connected app in the Gemini web app.
   - Run `weekly_digest.yml` via `workflow_dispatch` to verify email delivery.
