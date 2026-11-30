import { ShieldAlert } from 'lucide-react';

interface Props {
  compact?: boolean;
  datasetName?: string;
}

export function DataDisclaimer({ compact = false, datasetName }: Props) {
  return (
    <div
      role="status"
      aria-label="Synthetic data and human-in-the-loop governance notice"
      className={`rounded-lg border border-amber-300 bg-amber-50 text-amber-950 ${
        compact ? 'px-3 py-2 text-xs' : 'px-4 py-3 text-sm'
      }`}
    >
      <div className="flex items-start gap-2.5">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
        <div className="space-y-0.5">
          <p className="font-semibold">
            SYNTHETIC DEMO DATA — Prototype Decision-Support Layer (Not Official CM Helpline 181 Statistics)
          </p>
          {!compact && (
            <p className="text-xs text-amber-900">
              {datasetName ? `Active dataset: ${datasetName}. ` : ''}
              Insights use transparent TF-IDF cosine similarity and domain heuristics to assist officers. Unverified
              hypotheses must not trigger automated punitive actions against officers or citizens.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
