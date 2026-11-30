interface ConfidenceBadgeProps {
  level: 'Low' | 'Moderate' | 'High';
  score?: number;
}

export function ConfidenceBadge({ level, score }: ConfidenceBadgeProps) {
  const styles = {
    High: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    Moderate: 'bg-amber-50 text-amber-800 border-amber-200',
    Low: 'bg-slate-100 text-slate-700 border-slate-300',
  }[level];

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${styles}`}
      title="Confidence reflects cluster size, cosine similarity, and reopen corroboration — not verified causation"
    >
      <span>{level} Confidence</span>
      {score !== undefined && <span className="opacity-75">({Math.round(score * 100)}%)</span>}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: 'Critical' | 'High' | 'Medium' | 'Low' }) {
  const styles = {
    Critical: 'bg-rose-50 text-rose-800 border-rose-200',
    High: 'bg-orange-50 text-orange-800 border-orange-200',
    Medium: 'bg-sky-50 text-sky-800 border-sky-200',
    Low: 'bg-slate-100 text-slate-700 border-slate-200',
  }[priority];

  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${styles}`}>
      {priority} Priority
    </span>
  );
}
