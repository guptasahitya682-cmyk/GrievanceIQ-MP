import type { ReactNode } from 'react';

interface StatCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  icon: ReactNode;
  accent?: 'navy' | 'teal' | 'amber' | 'rose';
}

export function StatCard({ label, value, sublabel, icon, accent = 'navy' }: StatCardProps) {
  const accentStyles = {
    navy: 'bg-slate-100 text-slate-700',
    teal: 'bg-teal-50 text-teal-700',
    amber: 'bg-amber-50 text-amber-700',
    rose: 'bg-rose-50 text-rose-700',
  }[accent];

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900">{value}</p>
          {sublabel && <p className="mt-1 text-xs text-slate-600">{sublabel}</p>}
        </div>
        <div className={`rounded-lg p-2.5 ${accentStyles}`} aria-hidden="true">
          {icon}
        </div>
      </div>
    </div>
  );
}
