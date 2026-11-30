import { useEffect, useState } from 'react';
import { Download, FileText } from 'lucide-react';
import { api } from '../api/client';
import type { DistrictSummary } from '../types';

export function ReportsAnalytics({ refreshSignal }: { refreshSignal: number }) {
  const [summary, setSummary] = useState<{
    dataset_name: string;
    synthetic_disclaimer: string;
    available_departments?: string[];
    available_districts?: string[];
    metrics: Record<string, number>;
    district_summary: DistrictSummary[];
    markdown_preview: string;
  } | null>(null);
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getReportsSummary({ department, district })
      .then(setSummary)
      .catch((err: Error) => setError(err.message));
  }, [department, district, refreshSignal]);

  if (error) {
    return <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{error}</div>;
  }
  if (!summary) {
    return <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">Compiling analytical report...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap gap-3">
          <div>
            <label htmlFor="rep-dept" className="block text-xs font-semibold text-slate-600">Filter Department</label>
            <select
              id="rep-dept"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Departments</option>
              {(summary.available_departments ?? []).map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="rep-dist" className="block text-xs font-semibold text-slate-600">Filter District</label>
            <select
              id="rep-dist"
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Districts</option>
              {(summary.available_districts ?? summary.district_summary.map((d) => d.district)).map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <a
            href={api.downloadReportUrl({ department, district })}
            download
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-700"
          >
            <Download className="h-4 w-4" /> Download Analytical Report (.md)
          </a>
          <a
            href={api.exportCsvUrl({ department, district })}
            download
            className="inline-flex items-center gap-1.5 rounded-lg bg-civic-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <Download className="h-4 w-4" /> Export Dataset (.csv)
          </a>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {Object.entries(summary.metrics).map(([key, val]) => (
          <div key={key} className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm">
            <p className="text-[11px] font-semibold uppercase text-slate-500">{key.replace(/_/g, ' ')}</p>
            <p className="mt-1 text-xl font-bold text-slate-900">{val}</p>
          </div>
        ))}
      </div>

      {/* District Summary Table */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-bold text-slate-900">District Preventive Performance Table</h3>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left font-semibold text-slate-600">
              <tr>
                <th className="px-3 py-2">District</th>
                <th className="px-3 py-2">Total</th>
                <th className="px-3 py-2">Repeat</th>
                <th className="px-3 py-2">Repeat %</th>
                <th className="px-3 py-2">Reopened</th>
                <th className="px-3 py-2">Unresolved</th>
                <th className="px-3 py-2">Hotspot Score</th>
                <th className="px-3 py-2">Top Department</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summary.district_summary.map((d) => (
                <tr key={d.district}>
                  <td className="px-3 py-2 font-bold text-slate-900">{d.district}</td>
                  <td className="px-3 py-2">{d.total_complaints}</td>
                  <td className="px-3 py-2">{d.repeat_complaints}</td>
                  <td className="px-3 py-2 font-semibold text-amber-800">{d.repeat_rate_pct}%</td>
                  <td className="px-3 py-2">{d.reopened_complaints}</td>
                  <td className="px-3 py-2">{d.unresolved_complaints}</td>
                  <td className="px-3 py-2 font-bold">{d.hotspot_score}</td>
                  <td className="px-3 py-2">{d.top_department}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Markdown Report Preview */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-2 flex items-center gap-2 text-sm font-bold text-slate-900">
          <FileText className="h-4 w-4 text-teal-700" /> Report Document Preview
        </h3>
        <pre className="max-h-96 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-900 p-4 font-mono text-xs text-slate-100">
          {summary.markdown_preview}
        </pre>
      </section>
    </div>
  );
}
