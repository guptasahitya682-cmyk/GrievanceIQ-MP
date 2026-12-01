import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CopyCheck,
  FileWarning,
  Layers,
  RefreshCw,
  Repeat,
  ShieldCheck,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, isAbortError } from '../api/client';
import { ConfidenceBadge } from '../components/ConfidenceBadge';
import { StatCard } from '../components/StatCard';
import type { DashboardPayload, PageId } from '../types';

interface Props {
  onNavigate: (page: PageId) => void;
  refreshSignal: number;
  onMetaLoaded?: (meta: { datasetName: string; activeWarnings: number }) => void;
}

export function ExecutiveDashboard({ onNavigate, refreshSignal, onMetaLoaded }: Props) {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError('');
    api
      .getDashboard({ department, district, date_from: dateFrom, date_to: dateTo }, controller.signal)
      .then((res) => {
        setData(res);
        if (!department && !district && !dateFrom && !dateTo && onMetaLoaded) {
          onMetaLoaded({
            datasetName: res.dataset.name,
            activeWarnings: res.kpis.active_warnings,
          });
        }
      })
      .catch((err: unknown) => {
        if (!isAbortError(err)) {
          setError((err as Error).message);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => {
      controller.abort();
    };
  }, [department, district, dateFrom, dateTo, refreshSignal, onMetaLoaded]);

  if (loading && !data) {
    return <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">Loading executive intelligence...</div>;
  }

  if (error) {
    return <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{error}</div>;
  }

  if (!data) return null;

  return (
    <div className="space-y-6">
      {/* Filter Bar */}
      <section aria-label="Dashboard Filters" className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label htmlFor="dash-dept" className="block text-xs font-semibold text-slate-600">Department</label>
            <select
              id="dash-dept"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
            >
              <option value="">All Departments</option>
              {data.filters_available.departments.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="dash-dist" className="block text-xs font-semibold text-slate-600">District</label>
            <select
              id="dash-dist"
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
            >
              <option value="">All Districts</option>
              {data.filters_available.districts.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="dash-from" className="block text-xs font-semibold text-slate-600">From Date</label>
            <input
              id="dash-from"
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="dash-to" className="block text-xs font-semibold text-slate-600">To Date</label>
            <input
              id="dash-to"
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="flex items-end">
            <button
              type="button"
              onClick={() => {
                setDepartment('');
                setDistrict('');
                setDateFrom('');
                setDateTo('');
              }}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              <RefreshCw className="h-4 w-4" /> Reset Filters
            </button>
          </div>
        </div>
      </section>

      {/* KPI Grid */}
      <section aria-label="Key Performance Indicators" className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total Grievances Analyzed"
          value={data.kpis.total_complaints}
          sublabel={`${data.kpis.unresolved_complaints} currently unresolved`}
          icon={<Layers className="h-5 w-5" />}
          accent="navy"
        />
        <StatCard
          label="Repeat Complaint Rate"
          value={`${data.kpis.repeat_rate_pct}%`}
          sublabel={`${data.kpis.repeat_complaints} repeat · ${data.kpis.reopened_complaints} reopened (${data.kpis.reopen_rate_pct}%)`}
          icon={<Repeat className="h-5 w-5" />}
          accent="amber"
        />
        <StatCard
          label="Recurring Issue Clusters"
          value={data.kpis.recurring_clusters}
          sublabel={`${data.kpis.near_duplicate_pairs} near-duplicate pairs detected`}
          icon={<CopyCheck className="h-5 w-5" />}
          accent="teal"
        />
        <StatCard
          label="Active Early Warnings"
          value={data.kpis.active_warnings}
          sublabel={`${data.kpis.interventions_tracked} preventive interventions tracked`}
          icon={<AlertTriangle className="h-5 w-5" />}
          accent="rose"
        />
      </section>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Weekly Total vs. Repeat &amp; Reopened Volume</h3>
              <p className="text-xs text-slate-500">Tracks persistence of recurring complaints across weeks</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.weekly_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="week" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Area type="monotone" dataKey="total" name="Total" stroke="#0f1c32" fill="#cbd5e1" fillOpacity={0.45} />
                <Area type="monotone" dataKey="repeat" name="Repeat" stroke="#d97706" fill="#fde68a" fillOpacity={0.6} />
                <Area type="monotone" dataKey="reopened" name="Reopened" stroke="#e11d48" fill="#fecdd3" fillOpacity={0.5} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Department Recurrence &amp; Unresolved Backlog</h3>
              <p className="text-xs text-slate-500">Identifies where superficial closures drive repeat tickets</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.department_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="department" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="total" name="Total" fill="#1e293b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="repeat" name="Repeat" fill="#d97706" radius={[4, 4, 0, 0]} />
                <Bar dataKey="unresolved" name="Unresolved" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Actionable Summaries Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <FileWarning className="h-4 w-4 text-amber-600" /> Top Unverified Root-Cause Hypotheses
            </h3>
            <button
              type="button"
              onClick={() => onNavigate('root-causes')}
              className="text-xs font-semibold text-teal-700 hover:underline"
            >
              Open Root Cause Explorer &rarr;
            </button>
          </div>
          <div className="space-y-3">
            {data.top_hypotheses.map((hyp) => (
              <div key={hyp.hypothesis_id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-bold text-slate-800">{hyp.cluster_title}</span>
                  <ConfidenceBadge level={hyp.confidence_level} score={hyp.confidence_score} />
                </div>
                <p className="mt-1.5 text-xs text-slate-700">{hyp.hypothesis_summary}</p>
                <p className="mt-1 text-[11px] font-medium text-slate-500">
                  {hyp.related_complaint_count} related complaints · {hyp.verification_status}
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <ShieldCheck className="h-4 w-4 text-rose-600" /> Priority Early Warnings
            </h3>
            <button
              type="button"
              onClick={() => onNavigate('warnings')}
              className="text-xs font-semibold text-teal-700 hover:underline"
            >
              Open Early Warning Centre &rarr;
            </button>
          </div>
          <div className="space-y-3">
            {data.top_warnings.length === 0 && (
              <p className="text-xs text-slate-500">No spike or recurrence alerts triggered for the selected filter.</p>
            )}
            {data.top_warnings.map((w) => (
              <div key={w.alert_key} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-bold text-slate-900">{w.title}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      w.severity === 'Critical' ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {w.severity} · {w.status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-700">{w.explanation}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
