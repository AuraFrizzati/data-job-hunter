import { useEffect, useMemo, useState } from "react";
import { AlertCircle, BriefcaseBusiness, RefreshCw } from "lucide-react";
import { FilterBar } from "./components/FilterBar";
import { JobCard } from "./components/JobCard";
import { JobDetailDrawer } from "./components/JobDetailDrawer";
import { StatsHeader } from "./components/StatsHeader";
import { SAMPLE_JOBS } from "./lib/sampleJobs";
import { isSupabaseConfigured, supabase } from "./lib/supabase";
import type { FilterState, Job } from "./types/job";

const INITIAL_FILTERS: FilterState = {
  query: "",
  source: "all",
  minSalary: 0,
  includeUndisclosed: true,
  includeClosed: false,
  grade: "",
  location: "",
  roleTag: "",
  freshness: "all",
  sortBy: "newest",
};

export default function App() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState<FilterState>(INITIAL_FILTERS);
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);

  const loadJobs = async () => {
    setLoading(true);
    setError(null);
    if (!isSupabaseConfigured || !supabase) {
      setJobs(SAMPLE_JOBS);
      setLoading(false);
      return;
    }
    const { data, error: fetchError } = await supabase
      .from("jobs")
      .select(
        "id,source,external_id,url,title,employer,location,salary_text,salary_min,salary_max,grade_or_band,contract_type,working_pattern,description,matched_terms,posted_at,closing_at,first_seen_at,last_seen_at"
      )
      .order("first_seen_at", { ascending: false })
      .limit(500);

    if (fetchError) {
      setError(fetchError.message);
      setJobs([]);
    } else {
      setJobs((data as Job[]) || []);
    }
    setLoading(false);
  };

  useEffect(() => {
    void loadJobs();
  }, []);

  const availableGrades = useMemo(
    () =>
      Array.from(new Set(jobs.map((j) => j.grade_or_band).filter((g): g is string => Boolean(g)))).sort(),
    [jobs]
  );

  const availableRoleTags = useMemo(
    () => Array.from(new Set(jobs.flatMap((j) => j.matched_terms || []))).sort(),
    [jobs]
  );

  const filteredJobs = useMemo(() => {
    const q = filters.query.trim().toLowerCase();
    const loc = filters.location.trim().toLowerCase();
    const now = Date.now();
    const dayMs = 24 * 60 * 60 * 1000;

    const list = jobs.filter((job) => {
      if (!filters.includeClosed && job.closing_at && new Date(job.closing_at).getTime() < now) {
        return false;
      }
      if (filters.source !== "all" && job.source !== filters.source) return false;
      if (filters.grade && job.grade_or_band !== filters.grade) return false;
      if (filters.roleTag && !(job.matched_terms || []).includes(filters.roleTag)) return false;

      if (q) {
        const hay = [
          job.title,
          job.employer,
          job.location,
          job.description,
          job.grade_or_band,
          ...(job.matched_terms || []),
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }

      if (loc) {
        const locHay = [job.location, job.working_pattern, job.description]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        if (!locHay.includes(loc)) return false;
      }

      if (filters.minSalary > 0) {
        const top = job.salary_max ?? job.salary_min;
        if (top === null) {
          if (!filters.includeUndisclosed) return false;
        } else if (top < filters.minSalary) {
          return false;
        }
      }

      if (filters.freshness === "24h" && now - new Date(job.first_seen_at).getTime() > dayMs) {
        return false;
      }
      if (filters.freshness === "7d" && now - new Date(job.first_seen_at).getTime() > 7 * dayMs) {
        return false;
      }
      if (filters.freshness === "closing_7d") {
        if (!job.closing_at) return false;
        const diff = new Date(job.closing_at).getTime() - now;
        if (diff < 0 || diff > 7 * dayMs) return false;
      }

      return true;
    });

    return list.sort((a, b) => {
      if (filters.sortBy === "salary_desc") {
        return (b.salary_max ?? b.salary_min ?? 0) - (a.salary_max ?? a.salary_min ?? 0);
      }
      if (filters.sortBy === "closing") {
        const aTime = a.closing_at ? new Date(a.closing_at).getTime() : Number.MAX_SAFE_INTEGER;
        const bTime = b.closing_at ? new Date(b.closing_at).getTime() : Number.MAX_SAFE_INTEGER;
        return aTime - bTime;
      }
      return new Date(b.first_seen_at).getTime() - new Date(a.first_seen_at).getTime();
    });
  }, [jobs, filters]);

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-sky-700 p-2.5 text-white shadow-sm">
              <BriefcaseBusiness className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-900">Data Job Hunter</h1>
              <p className="text-xs text-slate-500">
                NHS Jobs &amp; UK Civil Service &middot; Cardiff / hybrid &middot; Band 7+ &amp; equivalents
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void loadJobs()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-5 px-4 py-6 sm:px-6 lg:px-8">
        {!isSupabaseConfigured && (
          <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-sm text-amber-900">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <p>
              <strong>Preview mode:</strong> Showing sample postings because{" "}
              <code className="rounded bg-amber-100 px-1 py-0.5 text-xs">VITE_SUPABASE_URL</code> and{" "}
              <code className="rounded bg-amber-100 px-1 py-0.5 text-xs">VITE_SUPABASE_PUBLISHABLE_KEY</code>{" "}
              are not configured yet.
            </p>
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
            Failed to load jobs from Supabase: {error}
          </div>
        )}

        <StatsHeader allJobs={jobs} filteredCount={filteredJobs.length} />

        <FilterBar
          filters={filters}
          onChange={setFilters}
          onReset={() => setFilters(INITIAL_FILTERS)}
          availableGrades={availableGrades}
          availableRoleTags={availableRoleTags}
        />

        {loading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-52 animate-pulse rounded-xl border border-slate-200 bg-white p-5" />
            ))}
          </div>
        ) : filteredJobs.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center">
            <p className="text-sm font-medium text-slate-700">No jobs match the current filters.</p>
            <button
              type="button"
              onClick={() => setFilters(INITIAL_FILTERS)}
              className="mt-3 rounded-lg bg-sky-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-800"
            >
              Reset filters
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {filteredJobs.map((job) => (
              <JobCard key={`${job.source}-${job.external_id}`} job={job} onSelect={setSelectedJob} />
            ))}
          </div>
        )}
      </main>

      <JobDetailDrawer job={selectedJob} onClose={() => setSelectedJob(null)} />
    </div>
  );
}
