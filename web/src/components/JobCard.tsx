import { Building2, Calendar, ExternalLink, MapPin, Wallet } from "lucide-react";
import type { Job } from "../types/job";

interface JobCardProps {
  job: Job;
  onSelect: (job: Job) => void;
}

function formatClosingBadge(closingAt: string | null): { text: string; urgent: boolean } | null {
  if (!closingAt) return null;
  const diffDays = Math.ceil((new Date(closingAt).getTime() - Date.now()) / (24 * 60 * 60 * 1000));
  if (diffDays < 0) return { text: "Closed", urgent: true };
  if (diffDays <= 5) return { text: `Closes in ${diffDays}d`, urgent: true };
  return {
    text: `Closes ${new Date(closingAt).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}`,
    urgent: false,
  };
}

export function JobCard({ job, onSelect }: JobCardProps) {
  const sourceLabel = job.source === "nhs_jobs" ? "NHS Jobs" : "Civil Service";
  const sourceClasses =
    job.source === "nhs_jobs"
      ? "bg-blue-50 text-blue-700 ring-blue-200"
      : "bg-purple-50 text-purple-700 ring-purple-200";
  const closingBadge = formatClosingBadge(job.closing_at);

  return (
    <article
      onClick={() => onSelect(job)}
      className="group flex cursor-pointer flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-sky-300 hover:shadow-md"
    >
      <div>
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ${sourceClasses}`}>
            {sourceLabel}
          </span>
          {job.grade_or_band && (
            <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
              {job.grade_or_band}
            </span>
          )}
          {closingBadge && (
            <span
              className={`ml-auto inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${
                closingBadge.urgent ? "bg-amber-50 text-amber-800" : "bg-slate-50 text-slate-600"
              }`}
            >
              <Calendar className="h-3 w-3" />
              {closingBadge.text}
            </span>
          )}
        </div>

        <h3 className="text-base font-semibold text-slate-900 group-hover:text-sky-700">
          {job.title}
        </h3>

        <div className="mt-2 space-y-1 text-sm text-slate-600">
          {job.employer && (
            <p className="flex items-center gap-1.5">
              <Building2 className="h-4 w-4 shrink-0 text-slate-400" />
              <span className="truncate">{job.employer}</span>
            </p>
          )}
          {job.location && (
            <p className="flex items-center gap-1.5">
              <MapPin className="h-4 w-4 shrink-0 text-slate-400" />
              <span className="truncate">{job.location}</span>
            </p>
          )}
          <p className="flex items-center gap-1.5 font-medium text-slate-800">
            <Wallet className="h-4 w-4 shrink-0 text-slate-400" />
            <span>{job.salary_text || "Salary not disclosed"}</span>
          </p>
        </div>

        {job.description && (
          <p className="mt-3 line-clamp-2 text-sm text-slate-500">{job.description}</p>
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
        <div className="flex flex-wrap gap-1">
          {job.matched_terms.slice(0, 3).map((term) => (
            <span
              key={term}
              className="rounded bg-emerald-50 px-1.5 py-0.5 text-[11px] font-medium text-emerald-700"
            >
              {term}
            </span>
          ))}
        </div>
        <a
          href={job.url}
          target="_blank"
          rel="noopener noreferrer"
          onClick={(e) => e.stopPropagation()}
          className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 hover:text-sky-900"
        >
          Apply
          <ExternalLink className="h-3.5 w-3.5" />
        </a>
      </div>
    </article>
  );
}
