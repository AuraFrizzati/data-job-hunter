import { RotateCcw, Search } from "lucide-react";
import type { FilterState, FreshnessFilter, JobSource, SortOption } from "../types/job";

interface FilterBarProps {
  filters: FilterState;
  onChange: (next: FilterState) => void;
  onReset: () => void;
  availableGrades: string[];
  availableRoleTags: string[];
}

export function FilterBar({
  filters,
  onChange,
  onReset,
  availableGrades,
  availableRoleTags,
}: FilterBarProps) {
  const update = <K extends keyof FilterState>(key: K, value: FilterState[K]) =>
    onChange({ ...filters, [key]: value });

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2">
          <label className="mb-1 block text-xs font-medium text-slate-600">
            Keyword / Job Title / Employer
          </label>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={filters.query}
              onChange={(e) => update("query", e.target.value)}
              placeholder="e.g. Python, bioinformatician, ONS, Cardiff..."
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">Source</label>
          <select
            value={filters.source}
            onChange={(e) => update("source", e.target.value as "all" | JobSource)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
          >
            <option value="all">All sources</option>
            <option value="nhs_jobs">NHS Jobs</option>
            <option value="civil_service">UK Civil Service</option>
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">Location / Hybrid</label>
          <input
            type="text"
            value={filters.location}
            onChange={(e) => update("location", e.target.value)}
            placeholder="Cardiff, Newport, Hybrid..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">
            Min. Salary (£): {filters.minSalary > 0 ? `£${filters.minSalary.toLocaleString("en-GB")}` : "Any"}
          </label>
          <div className="flex items-center gap-2">
            <input
              type="range"
              min={0}
              max={85000}
              step={2500}
              value={filters.minSalary}
              onChange={(e) => update("minSalary", Number(e.target.value))}
              className="w-full accent-sky-600"
            />
            <button
              type="button"
              onClick={() => update("minSalary", 50000)}
              className="shrink-0 rounded-md border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] font-medium text-sky-700 hover:bg-sky-100"
              title="NHS Wales Band 7 starts at £50,129 (2026/27)"
            >
              Band 7+
            </button>
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">Band / Grade</label>
          <select
            value={filters.grade}
            onChange={(e) => update("grade", e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
          >
            <option value="">All bands / grades</option>
            {availableGrades.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">Role Keyword</label>
          <select
            value={filters.roleTag}
            onChange={(e) => update("roleTag", e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
          >
            <option value="">All matched roles</option>
            {availableRoleTags.map((tag) => (
              <option key={tag} value={tag}>
                {tag}
              </option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Freshness</label>
            <select
              value={filters.freshness}
              onChange={(e) => update("freshness", e.target.value as FreshnessFilter)}
              className="w-full rounded-lg border border-slate-300 px-2 py-2 text-sm focus:border-sky-500 focus:outline-none"
            >
              <option value="all">Last 30d</option>
              <option value="24h">New 24h</option>
              <option value="7d">Last 7d</option>
              <option value="closing_7d">Closing 7d</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Sort</label>
            <select
              value={filters.sortBy}
              onChange={(e) => update("sortBy", e.target.value as SortOption)}
              className="w-full rounded-lg border border-slate-300 px-2 py-2 text-sm focus:border-sky-500 focus:outline-none"
            >
              <option value="newest">Newest</option>
              <option value="closing">Closing soon</option>
              <option value="salary_desc">Highest pay</option>
            </select>
          </div>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
        <div className="flex flex-wrap items-center gap-4">
          <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={filters.includeUndisclosed}
              onChange={(e) => update("includeUndisclosed", e.target.checked)}
              className="rounded border-slate-300 accent-sky-600"
            />
            Include roles without listed salary
          </label>
          <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={filters.includeClosed}
              onChange={(e) => update("includeClosed", e.target.checked)}
              className="rounded border-slate-300 accent-sky-600"
            />
            Show closed roles
          </label>
        </div>
        <button
          type="button"
          onClick={onReset}
          className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset filters
        </button>
      </div>
    </div>
  );
}
