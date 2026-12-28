# data-job-hunter

Daily Python job scraper for **NHS Jobs** and **UK Civil Service Jobs** with:

- **Configurable YAML profile** (`config/search_profiles.yaml`, copied from `config/search_profiles.example.yaml`) — pre-configured for **data analyst / data scientist / data engineer / bioinformatician**, **Cardiff (~25-mile radius) or hybrid/remote**, and **NHS Wales Band 7+ (£50,129+ in 2026/27) & Civil Service equivalents (SEO / Grade 7 / Grade 6)**.
- **Supabase (PostgreSQL)** storage with a **30-day rolling retention window**, full-text search index, and Row Level Security (RLS) `SELECT`-only access for browsers.
- **Vite + React + Tailwind web app** (`web/`) deployed to **GitHub Pages** for live filtering by keyword, source, location/hybrid, pay/Band 7+, grade, role, and closing date.
- **FastMCP server** (`src/job_hunter/mcp_server.py`) for **FastMCP Gateway**, targeting the **Gemini app**.
- **Weekly email digest** (`src/job_hunter/digest.py`) via **Resend API** or **Gmail SMTP**.

See [`docs/plan.md`](docs/plan.md) for the full architecture and decisions.

---

## Quick Start (Local)

### 1. Python scraper, digest & MCP

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Run unit tests & lint
pytest -v
ruff check src tests

# Dry-run scrapers without writing to Supabase
job-hunter scrape --source all --dry-run --limit 5
```

### 2. Web app (preview mode works without Supabase)

```bash
cd web
npm install
npm run dev
```

To connect the web app to your Supabase database locally, copy `web/.env.example` to `web/.env.local` and fill in `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`.

---

## Cloud Setup Guide (Free Tier)

### 1. Create Supabase Project & Schema
1. Create a free project at [supabase.com](https://supabase.com).
2. Open the **SQL Editor** and run [`db/migrations/001_init.sql`](db/migrations/001_init.sql).
3. Copy:
   - **Transaction/Session Pooler connection string** (IPv4-compatible for GitHub Actions) → `DATABASE_URL`
   - **Project URL** → `VITE_SUPABASE_URL`
   - **Publishable API key** (`sb_publishable_...`) → `VITE_SUPABASE_PUBLISHABLE_KEY`

### 2. Configure GitHub Repository Secrets
In **Settings → Secrets and variables → Actions**, add:

| Secret | Required for | Notes |
| :--- | :--- | :--- |
| `DATABASE_URL` | Daily scraper & weekly digest | Supabase pooler URI (`*.pooler.supabase.com`) |
| `VITE_SUPABASE_URL` | Web app (GitHub Pages) | `https://<ref>.supabase.co` |
| `VITE_SUPABASE_PUBLISHABLE_KEY` | Web app (GitHub Pages) | Public publishable key (`sb_publishable_...`, protected by RLS `SELECT`-only) |
| `DIGEST_TO_EMAIL` | Weekly email digest | Your email address |
| `RESEND_API_KEY` | Weekly email digest (option A) | Free tier at [resend.com](https://resend.com) (100 emails/day) |
| `DIGEST_FROM_EMAIL` | Weekly email digest (optional) | Defaults to `Data Job Hunter <onboarding@resend.dev>` |
| `SMTP_USER` / `SMTP_PASSWORD` | Weekly email digest (option B) | Gmail address + App Password if not using Resend |

### 3. Enable GitHub Pages
1. Go to **Settings → Pages**.
2. Set **Source** to **GitHub Actions**.
3. Run the **Deploy Web App to GitHub Pages** workflow (`.github/workflows/deploy_web.yml`).

### 4. Deploy FastMCP Server to FastMCP Gateway (for Gemini app)
1. Push this repo to GitHub and sign in to [FastMCP Gateway](https://gofastmcp.com/docs/deployment/fastmcp-gateway).
2. Create a server pointing to `src/job_hunter/mcp_server.py` (exporting `mcp`).
3. Set `DATABASE_URL` (ideally a read-only Postgres role) in the Gateway environment variables.
4. Copy the generated HTTPS URL (`https://<your-server>.fastmcp.app/mcp`).
5. In the **Gemini web app**, open **Customize → Connectors** (or **Settings → Connected Apps**), add a custom MCP app with that URL, and complete the OAuth flow.

### 5. Test Workflows Manually
In GitHub **Actions**:
- Trigger **Daily Job Scrape** (`workflow_dispatch`, try `dry_run=true` first, then `dry_run=false`).
- Trigger **Weekly Email Digest** (`workflow_dispatch`, try `dry_run=true` first, then `dry_run=false`).

---

## Customizing for Another User
Copy `config/search_profiles.example.yaml` to `config/search_profiles.yaml` and adjust `keywords`, `exclude_title_terms`, `location`, `salary`, and `sources`. No code changes are required.