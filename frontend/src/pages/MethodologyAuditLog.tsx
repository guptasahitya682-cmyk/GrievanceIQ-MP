import { useEffect, useState } from 'react';
import { BookOpenCheck, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';
import type { AuditLogItem } from '../types';

export function MethodologyAuditLog({ refreshSignal }: { refreshSignal: number }) {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getAuditLogs(100)
      .then((res) => setLogs(res.logs))
      .catch((err: Error) => setError(err.message));
  }, [refreshSignal]);

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <BookOpenCheck className="h-5 w-5 text-teal-700" /> Analytical Methodology &amp; Honest Limitations
        </h3>
        <div className="mt-3 grid grid-cols-1 gap-4 text-xs text-slate-700 md:grid-cols-2">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2">
            <h4 className="font-bold text-slate-900">1. Transparent Similarity &amp; Clustering (Not a Trained Black-Box Model)</h4>
            <p>
              Repeat Pattern Radar normalizes Devanagari Hindi, Hinglish, and English text using Unicode NFKC normalization,
              stopword filtering, and bilingual concept bridging, then computes Scikit-learn TF-IDF (1–2 word n-grams)
              and cosine similarity combined with department/service/time-window cohesion.
            </p>
            <p>
              This is a deterministic statistical text-similarity pipeline — it is intentionally transparent and is{' '}
              <strong>not</strong> described or used as a trained deep-learning classifier.
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2">
            <h4 className="font-bold text-slate-900">2. Root-Cause Hypotheses &amp; Non-Causal Impact Tracking</h4>
            <p>
              Root Cause Explorer maps domain keywords, reopen ratios, and cluster density to candidate service-delivery
              hypotheses. Every hypothesis is explicitly labeled <em>Unverified</em> and displays confidence limitations.
            </p>
            <p>
              Intervention Impact Tracker compares recorded grievance counts before vs. after an intervention window; observed
              reductions represent correlation and do not prove causation without field verification.
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2">
            <h4 className="font-bold text-slate-900">3. Privacy, PII Redaction &amp; Human-in-the-Loop Governance</h4>
            <p>
              No complainant names, phone numbers, Aadhaar IDs, emails, or street-level addresses are displayed. Uploaded CSV
              text is scrubbed via regex redaction before storage and audit logging.
            </p>
            <p>
              GrievanceIQ MP strictly supports preventive officer planning — it never auto-penalizes complainants or officers.
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2">
            <h4 className="font-bold text-slate-900">4. Prototype Persistence Notice (SQLite vs. Production)</h4>
            <p>
              This prototype stores datasets, officer decisions, interventions, and audit logs in SQLite for self-contained
              local/demo operation. For multi-replica Cloud Run deployment, SQLite ephemeral container storage must be
              replaced with Cloud SQL (PostgreSQL).
            </p>
          </div>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900">
          <ShieldCheck className="h-4 w-4 text-emerald-700" /> Governance &amp; Officer Action Audit Log ({logs.length})
        </h3>
        {error && <div role="alert" className="mb-3 rounded bg-rose-50 p-3 text-xs text-rose-800">{error}</div>}
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left font-semibold text-slate-600">
              <tr>
                <th className="px-3 py-2">Timestamp (UTC)</th>
                <th className="px-3 py-2">Action</th>
                <th className="px-3 py-2">Actor</th>
                <th className="px-3 py-2">Entity</th>
                <th className="px-3 py-2">Summary (PII Redacted)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50">
                  <td className="px-3 py-2 font-mono text-[11px] text-slate-500">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="px-3 py-2">
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-slate-800">
                      {log.action_type}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-medium text-slate-800">{log.actor}</td>
                  <td className="px-3 py-2 text-slate-600">
                    {log.entity_type} #{log.entity_id}
                  </td>
                  <td className="px-3 py-2 text-slate-700">{log.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
