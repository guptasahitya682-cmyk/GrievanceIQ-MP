import { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Info, Search } from 'lucide-react';
import { api, isAbortError } from '../api/client';
import { ConfidenceBadge } from '../components/ConfidenceBadge';
import type { RootCauseHypothesis } from '../types';

export function RootCauseExplorer({ refreshSignal }: { refreshSignal: number }) {
  const [hypotheses, setHypotheses] = useState<RootCauseHypothesis[]>([]);
  const [notice, setNotice] = useState('');
  const [departments, setDepartments] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError('');
    api
      .getRootCauses({ department, district }, controller.signal)
      .then((res) => {
        setHypotheses(res.hypotheses);
        setNotice(res.governance_notice);
        setDepartments(res.available_departments);
        setDistricts(res.available_districts);
      })
      .catch((err: unknown) => {
        if (!isAbortError(err)) setError((err as Error).message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => {
      controller.abort();
    };
  }, [department, district, refreshSignal]);

  return (
    <div className="space-y-5">
      {notice && (
        <div className="flex items-start gap-2.5 rounded-xl border border-sky-200 bg-sky-50 p-4 text-xs text-sky-950">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
          <p>{notice}</p>
        </div>
      )}

      <div className="flex flex-wrap gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="min-w-[200px] flex-1">
          <label htmlFor="rc-dept" className="block text-xs font-semibold text-slate-600">Filter by Department</label>
          <select
            id="rc-dept"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Departments</option>
            {departments.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="min-w-[200px] flex-1">
          <label htmlFor="rc-dist" className="block text-xs font-semibold text-slate-600">Filter by District</label>
          <select
            id="rc-dist"
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Districts</option>
            {districts.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
      </div>

      {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{error}</div>}
      {loading && <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">Generating evidence-backed root-cause hypotheses...</div>}

      {!loading && hypotheses.map((hyp) => (
        <article key={hyp.hypothesis_id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700">
                  {hyp.hypothesis_id}
                </span>
                <ConfidenceBadge level={hyp.confidence_level} score={hyp.confidence_score} />
                <span className="rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                  {hyp.verification_status}
                </span>
              </div>
              <h3 className="mt-2 text-base font-bold text-slate-900">{hyp.root_cause_category}</h3>
              <p className="text-xs text-slate-600">
                Cluster: <strong>{hyp.cluster_title}</strong> · {hyp.department} ({hyp.service_category}) · Districts:{' '}
                <strong>{hyp.affected_districts.join(', ')}</strong>
              </p>
              <p className="mt-0.5 text-xs text-slate-500">
                Related complaints: <strong>{hyp.related_complaint_count}</strong> · Window:{' '}
                {new Date(hyp.time_period_start).toLocaleDateString()} to {new Date(hyp.time_period_end).toLocaleDateString()}
              </p>
            </div>
          </div>

          <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3.5">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Root-Cause Hypothesis</p>
            <p className="mt-1 text-sm text-slate-800">{hyp.hypothesis_summary}</p>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div>
              <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-teal-800">
                <CheckCircle2 className="h-3.5 w-3.5" /> Why This Hypothesis Was Suggested
              </h4>
              <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-700">
                {hyp.why_suggested.map((reason, idx) => <li key={idx}>{reason}</li>)}
              </ul>
            </div>

            <div>
              <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-amber-800">
                <AlertCircle className="h-3.5 w-3.5" /> Confidence Limitations &amp; Caveats
              </h4>
              <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-700">
                {hyp.limitations.map((lim, idx) => <li key={idx}>{lim}</li>)}
              </ul>
            </div>
          </div>

          <div className="mt-4">
            <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-600">
              <Search className="h-3.5 w-3.5" /> Supporting Complaint Evidence ({hyp.supporting_evidence.length} samples)
            </h4>
            <div className="mt-2 grid grid-cols-1 gap-2 md:grid-cols-2">
              {hyp.supporting_evidence.map((ev) => (
                <div key={ev.complaint_id} className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <div className="flex justify-between text-[11px] font-semibold text-slate-500">
                    <span>{ev.complaint_id} · {ev.aggregated_location}</span>
                    <span>{ev.status}{ev.reopened ? ' (Reopened)' : ''}</span>
                  </div>
                  <p className="mt-1 text-slate-800">{ev.complaint_text}</p>
                </div>
              ))}
            </div>
          </div>
        </article>
      ))}
    </div>
  );
}
