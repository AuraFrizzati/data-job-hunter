-- Supabase PostgreSQL schema for data-job-hunter
-- Run this in the Supabase SQL Editor (or via psql) once when setting up your project.

CREATE TABLE IF NOT EXISTS jobs (
    id              BIGSERIAL PRIMARY KEY,
    source          TEXT NOT NULL CHECK (source IN ('nhs_jobs', 'civil_service')),
    external_id     TEXT NOT NULL,
    url             TEXT NOT NULL,
    title           TEXT NOT NULL,
    employer        TEXT,                  -- NHS Trust / Health Board or Civil Service Dept
    location        TEXT,
    salary_text     TEXT,
    salary_min      INTEGER,
    salary_max      INTEGER,
    grade_or_band   TEXT,                  -- e.g. 'Band 7', 'SEO', 'Grade 7'
    contract_type   TEXT,                  -- Permanent, Fixed-term, etc.
    working_pattern TEXT,                  -- Full-time, Part-time, Hybrid, Remote
    description     TEXT,
    matched_terms   TEXT[] NOT NULL DEFAULT '{}',
    posted_at       TIMESTAMPTZ,
    closing_at      TIMESTAMPTZ,
    first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    raw_hash        TEXT,
    search_vector   TSVECTOR GENERATED ALWAYS AS (
        to_tsvector(
            'english',
            coalesce(title, '') || ' ' ||
            coalesce(employer, '') || ' ' ||
            coalesce(location, '') || ' ' ||
            coalesce(grade_or_band, '') || ' ' ||
            coalesce(description, '')
        )
    ) STORED,
    UNIQUE (source, external_id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_last_seen_at  ON jobs (last_seen_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_first_seen_at ON jobs (first_seen_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_closing_at    ON jobs (closing_at ASC);
CREATE INDEX IF NOT EXISTS idx_jobs_source        ON jobs (source);
CREATE INDEX IF NOT EXISTS idx_jobs_salary_max    ON jobs (salary_max DESC NULLS LAST);
CREATE INDEX IF NOT EXISTS idx_jobs_search_vector ON jobs USING GIN (search_vector);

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

CREATE INDEX IF NOT EXISTS idx_scrape_runs_started_at ON scrape_runs (started_at DESC);

-- Row Level Security (RLS) for safe browser reads via the public Supabase publishable key.
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE scrape_runs ENABLE ROW LEVEL SECURITY;

GRANT USAGE ON SCHEMA public TO anon, authenticated;
GRANT SELECT ON TABLE jobs TO anon, authenticated;

DROP POLICY IF EXISTS "Public read access for jobs" ON jobs;
CREATE POLICY "Public read access for jobs"
    ON jobs
    FOR SELECT
    TO anon, authenticated
    USING (true);

-- Keep scrape_runs locked down (no public SELECT policy) so raw scraper error logs
-- are not exposed via the public publishable key.
DROP POLICY IF EXISTS "Public read access for scrape_runs" ON scrape_runs;

-- Note: INSERT / UPDATE / DELETE are intentionally NOT granted to anon/authenticated.
-- The daily scraper connects via DATABASE_URL (postgres/service role) to write and prune rows.
-- The FastMCP server can use a dedicated read-only role or the anon key.
