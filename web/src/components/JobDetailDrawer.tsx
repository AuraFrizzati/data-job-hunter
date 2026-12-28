import { Building2, Calendar, ExternalLink, MapPin, Wallet, X } from "lucide-react";
import type { Job } from "../types/job";

interface JobDetailDrawerProps {
  job: Job | null;
  onClose: () => void;
}

export function JobDetailDrawer({ job, onClose }: JobDetailDrawerProps) {
  if (!job) return null;

  const sourceLabel = job.source === "nhs_jobs" ? "NHS Jobs" : "UK Civil Service Jobs";

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-[1px]" onClick={onClose}>
      <aside
        className="flex h-full w-full max-w-lg flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between border-b border-slate-200 p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-sky-700">
              {sourceLabel} {job.grade_or_band ? `• ${job.grade_or_band}` : ""}
            </p>
            <h2 className="mt-1 text-xl font-bold text-slate-900">{job.title}</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
            aria-label="Close details"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          <div className="space-y-2.5 rounded-xl bg-slate-50 p-4 text-sm text-slate-700">
            {job.employer && (
              <p className="flex items-center gap-2">
                <Building2 className="h-4 w-4 text-slate-400" />
                <span>{job.employer}</span>
              </p>
            )}
            {job.location && (
              <p className="flex items-center gap-2">
                <MapPin className="h-4 w-4 text-slate-400" />
                <span>{job.location}</span>
              </p>
            )}
            <p className="flex items-center gap-2 font-medium text-slate-900">
              <Wallet className="h-4 w-4 text-slate-400" />
              <span>{job.salary_text || "Salary not disclosed"}</span>
            </p>
            {job.closing_at && (
              <p className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-slate-400" />
                <span>
                  Closes{" "}
                  {new Date(job.closing_at).toLocaleDateString("en-GB", {
                    day: "numeric",
                    month: "long",
                    year: "numeric",
                  })}
                </span>
              </p>
            )}
          </div>

          <div className="mt-5">
            <h3 className="text-sm font-semibold text-slate-900">Role Details</h3>
            <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-600">
              {job.description || "No summary text captured. Open the advert to view the full description."}
            </p>
          </div>

          {job.matched_terms.length > 0 && (
            <div className="mt-5">
              <h3 className="text-sm font-semibold text-slate-900">Matched Keywords</h3>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {job.matched_terms.map((term) => (
                  <span
                    key={term}
                    className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700"
                  >
                    {term}
                  </span>
                ))}
              </div>
            </div>
          )}

          <p className="mt-6 text-xs text-slate-400">
            First seen {new Date(job.first_seen_at).toLocaleDateString("en-GB")} &middot; Last seen{" "}
            {new Date(job.last_seen_at).toLocaleDateString("en-GB")} &middot; ID {job.external_id}
          </p>
        </div>

        <div className="border-t border-slate-200 p-4">
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-sky-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-800"
          >
            View &amp; Apply on {sourceLabel}
            <ExternalLink className="h-4 w-4" />
          </a>
        </div>
      </aside>
    </div>
  );
}
