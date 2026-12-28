export type JobSource = "nhs_jobs" | "civil_service";

export interface Job {
  id: number;
  source: JobSource;
  external_id: string;
  url: string;
  title: string;
  employer: string | null;
  location: string | null;
  salary_text: string | null;
  salary_min: number | null;
  salary_max: number | null;
  grade_or_band: string | null;
  contract_type: string | null;
  working_pattern: string | null;
  description: string | null;
  matched_terms: string[];
  posted_at: string | null;
  closing_at: string | null;
  first_seen_at: string;
  last_seen_at: string;
}

export type FreshnessFilter = "all" | "24h" | "7d" | "closing_7d";
export type SortOption = "newest" | "closing" | "salary_desc";

export interface FilterState {
  query: string;
  source: "all" | JobSource;
  minSalary: number;
  includeUndisclosed: boolean;
  includeClosed: boolean;
  grade: string;
  location: string;
  roleTag: string;
  freshness: FreshnessFilter;
  sortBy: SortOption;
}
