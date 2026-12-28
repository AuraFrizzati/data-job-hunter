import { Briefcase, Clock, Sparkles, TrendingUp } from "lucide-react";
import type { Job } from "../types/job";

interface StatsHeaderProps {
  allJobs: Job[];
  filteredCount: number;
}

export function StatsHeader({ allJobs, filteredCount }: StatsHeaderProps) {
  const now = Date.now();
  const dayMs = 24 * 60 * 60 * 1000;

  const newToday = allJobs.filter(
    (j) => now - new Date(j.first_seen_at).getTime() <= dayMs
  ).length;

  const closingSoon = allJobs.filter((j) => {
    if (!j.closing_at) return false;
    const diff = new Date(j.closing_at).getTime() - now;
    return diff >= 0 && diff <= 7 * dayMs;
  }).length;

  const salaries = allJobs
    .map((j) => j.salary_max ?? j.salary_min)
    .filter((s): s is number => s !== null);
  const avgMaxSalary = salaries.length
    ? Math.round(salaries.reduce((a, b) => a + b, 0) / salaries.length)
    : null;

  const cards = [
    {
      label: "Matching / Active",
      value: `${filteredCount} / ${allJobs.length}`,
      icon: Briefcase,
      color: "text-sky-700 bg-sky-50",
    },
    {
      label: "New (24h)",
      value: String(newToday),
      icon: Sparkles,
      color: "text-emerald-700 bg-emerald-50",
    },
    {
      label: "Closing in 7d",
      value: String(closingSoon),
      icon: Clock,
      color: "text-amber-700 bg-amber-50",
    },
    {
      label: "Avg. Top Salary",
      value: avgMaxSalary ? `£${avgMaxSalary.toLocaleString("en-GB")}` : "—",
      icon: TrendingUp,
      color: "text-indigo-700 bg-indigo-50",
    },
  ];

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <div className={`rounded-lg p-2.5 ${card.color}`}>
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-medium text-slate-500">{card.label}</p>
              <p className="text-lg font-semibold text-slate-900">{card.value}</p>
            </div>
          </div>
        );
      })}
    </div>
  );
}
