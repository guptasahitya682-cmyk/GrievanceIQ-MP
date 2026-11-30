import { useEffect, useState } from 'react';
import { AlertTriangle, BellRing, CheckCircle } from 'lucide-react';
import { api } from '../api/client';
import type { EarlyWarningAlert } from '../types';

export function EarlyWarningCentre({
  refreshSignal,
  onAlertsUpdated,
}: {
  refreshSignal: number;
  onAlertsUpdated: () => void;
}) {
  const [alerts, setAlerts] = useState<EarlyWarningAlert[]>([]);
  const [departments, setDepartments] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMsg, setStatusMsg] = useState('');

  const loadAlerts = () => {
    setLoading(true);
    api
      .getWarnings({ department, district })
      .then((res) => {
        setAlerts(res.alerts);
        setDepartments(res.available_departments);
        setDistricts(res.available_districts);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAlerts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [department, district, refreshSignal]);

  const submitFeedback = async (
    alertKey: string,
    status: EarlyWarningAlert['status'],
    feedback: string,
  ) => {
    setError('');
    setStatusMsg('');
    try {
      await api.submitWarningFeedback(alertKey, {
        status,
        officer_feedback: feedback,
        officer_name: 'District Warning Nodal Officer',
      });
      setStatusMsg(`Alert ${alertKey} updated to '${status}' and recorded in Audit Log.`);
      loadAlerts();
      onAlertsUpdated();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="min-w-[200px] flex-1">
          <label htmlFor="warn-dept" className="block text-xs font-semibold text-slate-600">Department</label>
          <select
            id="warn-dept"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Departments</option>
            {departments.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="min-w-[200px] flex-1">
          <label htmlFor="warn-dist" className="block text-xs font-semibold text-slate-600">District</label>
          <select
            id="warn-dist"
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Districts</option>
            {districts.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
      </div>

      {statusMsg && <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-900">{statusMsg}</div>}
      {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">{error}</div>}
      {loading && <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">Evaluating sudden spikes and unresolved recurring patterns...</div>}

      {!loading && alerts.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
          No early warning thresholds triggered for the selected filters.
        </div>
      )}

      {!loading && alerts.map((alert) => (
        <AlertCard key={alert.alert_key} alert={alert} onSubmit={submitFeedback} />
      ))}
    </div>
  );
}

function AlertCard({
  alert,
  onSubmit,
}: {
  alert: EarlyWarningAlert;
  onSubmit: (key: string, status: EarlyWarningAlert['status'], feedback: string) => Promise<void>;
}) {
  const [feedback, setFeedback] = useState(alert.officer_feedback || '');

  const sevStyles = {
    Critical: 'border-rose-300 bg-rose-50 text-rose-900',
    High: 'border-amber-300 bg-amber-50 text-amber-900',
    Moderate: 'border-sky-300 bg-sky-50 text-sky-900',
  }[alert.severity];

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-bold ${sevStyles}`}>
              <AlertTriangle className="h-3.5 w-3.5" /> {alert.severity}
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              {alert.alert_type}
            </span>
            <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-teal-800">
              State: {alert.status}
            </span>
          </div>
          <h3 className="mt-2 flex items-center gap-1.5 text-base font-bold text-slate-900">
            <BellRing className="h-4 w-4 text-rose-600" /> {alert.title}
          </h3>
          <p className="text-xs text-slate-600">
            {alert.department} · {alert.service_category} · <strong>{alert.district}</strong>
          </p>
        </div>

        <div className="grid grid-cols-3 gap-2 text-center text-xs">
          <div className="rounded-lg bg-slate-50 px-3 py-1.5">
            <div className="font-bold text-slate-900">{alert.recent_count}</div>
            <div className="text-[11px] text-slate-500">Recent</div>
          </div>
          <div className="rounded-lg bg-amber-50 px-3 py-1.5">
            <div className="font-bold text-amber-800">{alert.spike_ratio}x</div>
            <div className="text-[11px] text-amber-700">vs Baseline</div>
          </div>
          <div className="rounded-lg bg-rose-50 px-3 py-1.5">
            <div className="font-bold text-rose-800">{alert.unresolved_count}</div>
            <div className="text-[11px] text-rose-700">Unresolved</div>
          </div>
        </div>
      </div>

      <p className="mt-3 rounded-lg bg-slate-50 p-3 text-xs text-slate-800">{alert.explanation}</p>
      <p className="mt-2 text-xs text-teal-900">
        <strong>Recommended Preventive Action:</strong> {alert.recommended_action}
      </p>

      <div className="mt-3 space-y-1.5">
        <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Supporting Evidence</p>
        <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
          {alert.evidence_examples.map((ex) => (
            <div key={ex.complaint_id} className="rounded border border-slate-200 p-2 text-xs">
              <span className="font-mono text-[11px] font-semibold text-slate-700">
                {ex.complaint_id} ({ex.status}) · {ex.aggregated_location}:
              </span>{' '}
              <span className="text-slate-700">{ex.complaint_text}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
        <input
          type="text"
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
          placeholder="Record officer verification or field action note..."
          aria-label={`Officer feedback for ${alert.title}`}
          className="min-w-[240px] flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
        />
        <button
          type="button"
          onClick={() => onSubmit(alert.alert_key, 'acknowledged', feedback)}
          className="rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700"
        >
          Acknowledge
        </button>
        <button
          type="button"
          onClick={() => onSubmit(alert.alert_key, 'resolved', feedback)}
          className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
        >
          <CheckCircle className="h-3.5 w-3.5" /> Mark Resolved
        </button>
        <button
          type="button"
          onClick={() => onSubmit(alert.alert_key, 'dismissed', feedback)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
        >
          Dismiss
        </button>
      </div>
    </article>
  );
}
