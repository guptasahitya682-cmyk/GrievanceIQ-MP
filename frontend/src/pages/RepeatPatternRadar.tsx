import { useEffect, useState } from 'react';
import { GitCompare, Languages, Radar, SlidersHorizontal } from 'lucide-react';
import { api, isAbortError } from '../api/client';
import type { ClusterOut, NearDuplicatePair } from '../types';

export function RepeatPatternRadar({ refreshSignal }: { refreshSignal: number }) {
  const [clusters, setClusters] = useState<ClusterOut[]>([]);
  const [pairs, setPairs] = useState<NearDuplicatePair[]>([]);
  const [departments, setDepartments] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [threshold, setThreshold] = useState(0.32);
  const [minSize, setMinSize] = useState(3);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError('');
      api
        .getRadar(
          {
            department,
            district,
            similarity_threshold: threshold,
            min_cluster_size: minSize,
          },
          controller.signal,
        )
        .then((res) => {
          setClusters(res.clusters);
          setPairs(res.near_duplicate_pairs);
          setDepartments(res.available_departments);
          setDistricts(res.available_districts);
        })
        .catch((err: unknown) => {
          if (!isAbortError(err)) setError((err as Error).message);
        })
        .finally(() => {
          if (!controller.signal.aborted) setLoading(false);
        });
    }, 180);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [department, district, threshold, minSize, refreshSignal]);

  return (
    <div className="space-y-6">
      {/* Controls */}
      <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
          <SlidersHorizontal className="h-4 w-4 text-teal-700" />
          TF-IDF + Cosine Similarity Detection Controls
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="radar-dept" className="block text-xs font-semibold text-slate-600">Department</label>
            <select
              id="radar-dept"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Departments</option>
              {departments.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="radar-dist" className="block text-xs font-semibold text-slate-600">District</label>
            <select
              id="radar-dist"
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Districts</option>
              {districts.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="radar-thresh" className="block text-xs font-semibold text-slate-600">
              Cosine Threshold: <span className="font-bold text-teal-700">{threshold.toFixed(2)}</span>
            </label>
            <input
              id="radar-thresh"
              type="range"
              min={0.18}
              max={0.7}
              step={0.02}
              value={threshold}
              onChange={(e) => setThreshold(Number(e.target.value))}
              className="mt-2.5 w-full accent-teal-600"
            />
          </div>
          <div>
            <label htmlFor="radar-min" className="block text-xs font-semibold text-slate-600">Min Cluster Size</label>
            <select
              id="radar-min"
              value={minSize}
              onChange={(e) => setMinSize(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              {[2, 3, 5, 8, 10].map((v) => <option key={v} value={v}>{v}+ complaints</option>)}
            </select>
          </div>
        </div>
      </section>

      {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{error}</div>}
      {loading && <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">Computing TF-IDF vectors and cosine similarity clusters...</div>}

      {/* Clusters */}
      {!loading && (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Radar className="h-5 w-5 text-teal-700" />
              Detected Recurring Issue Clusters ({clusters.length})
            </h3>
            <span className="text-xs text-slate-500">Bilingual Hindi + English normalized TF-IDF clustering</span>
          </div>

          {clusters.length === 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
              No recurring clusters met the current threshold ({threshold.toFixed(2)}) and minimum size ({minSize}). Try lowering the similarity threshold.
            </div>
          )}

          {clusters.map((cluster) => (
            <article key={cluster.cluster_key} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700">
                      {cluster.cluster_key}
                    </span>
                    <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-800">
                      Avg Cosine Sim: {cluster.avg_similarity_score.toFixed(2)} (Max {cluster.max_similarity_score.toFixed(2)})
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700">
                      <Languages className="h-3 w-3" /> {cluster.languages_present.join(' + ').toUpperCase()}
                    </span>
                  </div>
                  <h4 className="mt-2 text-base font-bold text-slate-900">{cluster.title}</h4>
                  <p className="text-xs text-slate-600">
                    {cluster.department} · {cluster.service_category} · Zones: {cluster.aggregated_locations.join(', ')}
                  </p>
                </div>

                <div className="grid grid-cols-3 gap-2 text-center">
                  <div className="rounded-lg bg-slate-50 px-3 py-1.5">
                    <p className="text-lg font-bold text-slate-900">{cluster.complaint_count}</p>
                    <p className="text-[11px] text-slate-500">Complaints</p>
                  </div>
                  <div className="rounded-lg bg-amber-50 px-3 py-1.5">
                    <p className="text-lg font-bold text-amber-800">{cluster.repeat_count}</p>
                    <p className="text-[11px] text-amber-700">Repeat</p>
                  </div>
                  <div className="rounded-lg bg-rose-50 px-3 py-1.5">
                    <p className="text-lg font-bold text-rose-800">{cluster.reopened_count}</p>
                    <p className="text-[11px] text-rose-700">Reopened</p>
                  </div>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                {cluster.top_terms.map((term) => (
                  <span key={term} className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs text-slate-700">
                    #{term}
                  </span>
                ))}
              </div>

              <div className="mt-4 space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Representative Bilingual Complaint Examples
                </p>
                {cluster.examples.slice(0, 3).map((ex) => (
                  <div key={ex.complaint_id} className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                      <span className="font-mono font-semibold text-slate-700">
                        {ex.complaint_id} · {ex.district} · {ex.aggregated_location}
                      </span>
                      <span>
                        Lang: {ex.language.toUpperCase()} · Status: <strong>{ex.status}</strong> · Centroid Sim:{' '}
                        <strong>{ex.similarity_to_centroid.toFixed(2)}</strong>
                      </span>
                    </div>
                    <p className="mt-1 text-slate-800">{ex.complaint_text}</p>
                  </div>
                ))}
              </div>
            </article>
          ))}
        </section>
      )}

      {/* Near-duplicate pairs */}
      {!loading && pairs.length > 0 && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <GitCompare className="h-4 w-4 text-amber-600" />
            Top Exact &amp; Near-Duplicate Complaint Pairs ({pairs.length})
          </h3>
          <p className="mt-0.5 text-xs text-slate-500">
            Ranked by raw TF-IDF cosine similarity across normalized Hindi and English narratives
          </p>
          <div className="mt-3 overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left font-semibold text-slate-600">
                <tr>
                  <th className="px-3 py-2">Similarity</th>
                  <th className="px-3 py-2">Dept / District</th>
                  <th className="px-3 py-2">Complaint A</th>
                  <th className="px-3 py-2">Complaint B</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {pairs.slice(0, 10).map((p, idx) => (
                  <tr key={`${p.complaint_id_a}-${p.complaint_id_b}-${idx}`} className="hover:bg-slate-50">
                    <td className="px-3 py-2.5 align-top font-bold text-teal-700">
                      {(p.similarity_score * 100).toFixed(0)}%
                      {p.cross_language_hint && (
                        <span className="mt-1 block rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                          Cross-Lang
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 align-top text-slate-600">
                      <div className="font-semibold text-slate-800">{p.department}</div>
                      <div>{p.district}</div>
                    </td>
                    <td className="px-3 py-2.5 align-top text-slate-700">
                      <span className="font-mono text-[11px] font-semibold text-slate-900">{p.complaint_id_a}: </span>
                      {p.text_a}
                    </td>
                    <td className="px-3 py-2.5 align-top text-slate-700">
                      <span className="font-mono text-[11px] font-semibold text-slate-900">{p.complaint_id_b}: </span>
                      {p.text_b}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
