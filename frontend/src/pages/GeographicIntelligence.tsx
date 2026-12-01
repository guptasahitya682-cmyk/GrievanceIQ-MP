import { useEffect, useState } from 'react';
import { Lock, MapPin } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api, isAbortError } from '../api/client';
import { MPMap } from '../components/MPMap';
import type { DistrictSummary } from '../types';

export function GeographicIntelligence({ refreshSignal }: { refreshSignal: number }) {
  const [districtsData, setDistrictsData] = useState<DistrictSummary[]>([]);
  const [departments, setDepartments] = useState<string[]>([]);
  const [districtsList, setDistrictsList] = useState<string[]>([]);
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [privacyNotice, setPrivacyNotice] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError('');
    api
      .getGeography({ department, district }, controller.signal)
      .then((res) => {
        setDistrictsData(res.districts);
        setPrivacyNotice(res.privacy_notice);
        setDepartments(res.available_departments);
        setDistrictsList(res.available_districts);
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
    <div className="space-y-6">
      {privacyNotice && (
        <div className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-xs text-emerald-950">
          <Lock className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
          <p>{privacyNotice}</p>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-wrap gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="min-w-[200px] flex-1">
          <label htmlFor="geo-dept" className="block text-xs font-semibold text-slate-600">Department</label>
          <select
            id="geo-dept"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Departments</option>
            {departments.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="min-w-[200px] flex-1">
          <label htmlFor="geo-dist" className="block text-xs font-semibold text-slate-600">District Focus</label>
          <select
            id="geo-dist"
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Districts</option>
            {districtsList.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
      </div>

      {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{error}</div>}
      {loading && <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">Aggregating district and zone metrics...</div>}

      {!loading && (
        <>
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <MPMap districts={districtsData} selectedDistrict={district} onSelectDistrict={setDistrict} />

            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h3 className="text-sm font-semibold text-slate-900">District Volume, Repeat &amp; Unresolved Comparison</h3>
              <p className="mb-3 text-xs text-slate-500">Hotspots combine grievance volume, repeat rate, and reopened pressure</p>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={districtsData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="district" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="total_complaints" name="Total" fill="#0f1c32" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="repeat_complaints" name="Repeat" fill="#d97706" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="unresolved_complaints" name="Unresolved" fill="#e11d48" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* District & Zone Cards */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {districtsData.map((d) => (
              <section key={d.district} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="flex items-center gap-1.5 text-base font-bold text-slate-900">
                      <MapPin className="h-4 w-4 text-teal-700" /> {d.district}
                    </h4>
                    <p className="text-xs text-slate-600">
                      Top Dept: <strong>{d.top_department}</strong> · Primary Issue: <strong>{d.top_service}</strong>
                    </p>
                  </div>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-800">
                    Hotspot Score: {d.hotspot_score}
                  </span>
                </div>

                <div className="mt-3 grid grid-cols-4 gap-2 text-center text-xs">
                  <div className="rounded bg-slate-50 p-2">
                    <div className="font-bold text-slate-900">{d.total_complaints}</div>
                    <div className="text-[11px] text-slate-500">Total</div>
                  </div>
                  <div className="rounded bg-amber-50 p-2">
                    <div className="font-bold text-amber-800">{d.repeat_rate_pct}%</div>
                    <div className="text-[11px] text-amber-700">Repeat Rate</div>
                  </div>
                  <div className="rounded bg-rose-50 p-2">
                    <div className="font-bold text-rose-800">{d.reopened_complaints}</div>
                    <div className="text-[11px] text-rose-700">Reopened</div>
                  </div>
                  <div className="rounded bg-teal-50 p-2">
                    <div className="font-bold text-teal-800">{d.recurring_clusters}</div>
                    <div className="text-[11px] text-teal-700">Clusters</div>
                  </div>
                </div>

                <div className="mt-4">
                  <p className="text-xs font-semibold text-slate-600">Aggregated Ward / Zone Hotspots</p>
                  <div className="mt-1.5 space-y-1.5">
                    {d.zone_breakdown.map((z) => (
                      <div key={z.zone} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                        <div>
                          <span className="font-semibold text-slate-800">{z.zone}</span>
                          <span className="ml-2 text-slate-500">({z.top_service})</span>
                        </div>
                        <span className="font-semibold text-slate-700">
                          {z.count} total · {z.repeat_count} repeat · {z.unresolved_count} open
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </section>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
