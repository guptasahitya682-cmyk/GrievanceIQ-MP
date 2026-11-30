import { useEffect, useState } from 'react';
import { Check, Edit3, Lightbulb, X } from 'lucide-react';
import { api } from '../api/client';
import { ConfidenceBadge, PriorityBadge } from '../components/ConfidenceBadge';
import type { RecommendationItem } from '../types';

export function PreventionRecommendations({ refreshSignal }: { refreshSignal: number }) {
  const [items, setItems] = useState<RecommendationItem[]>([]);
  const [departments, setDepartments] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [modifiedText, setModifiedText] = useState('');
  const [notesText, setNotesText] = useState('');
  const [officerName, setOfficerName] = useState('District Nodal Officer');
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadRecommendations = () => {
    setLoading(true);
    api
      .getRecommendations({ department, district })
      .then((res) => {
        setItems(res.recommendations);
        setDepartments(res.available_departments);
        setDistricts(res.available_districts);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRecommendations();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [department, district, refreshSignal]);

  const handleDecision = async (
    clusterKey: string,
    decision: 'accepted' | 'rejected' | 'modified',
    customText?: string,
    notes?: string,
  ) => {
    setError('');
    setStatusMsg('');
    try {
      await api.decideRecommendation(clusterKey, {
        decision,
        modified_intervention: customText,
        officer_notes: notes,
        officer_name: officerName || 'Department Officer',
      });
      setEditingKey(null);
      setStatusMsg(`Recorded officer decision (${decision}) for ${clusterKey} in database & audit log.`);
      loadRecommendations();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm md:grid-cols-3">
        <div>
          <label htmlFor="rec-dept" className="block text-xs font-semibold text-slate-600">Department</label>
          <select
            id="rec-dept"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Departments</option>
            {departments.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="rec-dist" className="block text-xs font-semibold text-slate-600">District</label>
          <select
            id="rec-dist"
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Districts</option>
            {districts.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="rec-officer" className="block text-xs font-semibold text-slate-600">Acting Officer Role</label>
          <input
            id="rec-officer"
            type="text"
            value={officerName}
            onChange={(e) => setOfficerName(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
      </div>

      {statusMsg && <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-900">{statusMsg}</div>}
      {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">{error}</div>}
      {loading && <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">Preparing preventive recommendations...</div>}

      {!loading && items.map((rec) => {
        const isEditing = editingKey === rec.cluster_key;
        const decisionBadge = {
          pending: 'bg-slate-100 text-slate-700',
          accepted: 'bg-emerald-100 text-emerald-800',
          modified: 'bg-sky-100 text-sky-800',
          rejected: 'bg-rose-100 text-rose-800',
        }[rec.decision];

        return (
          <article key={rec.recommendation_id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700">
                    {rec.recommendation_id}
                  </span>
                  <PriorityBadge priority={rec.priority} />
                  <ConfidenceBadge level={rec.confidence_level} />
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${decisionBadge}`}>
                    Status: {rec.decision}
                  </span>
                </div>
                <h3 className="mt-2 flex items-center gap-1.5 text-base font-bold text-slate-900">
                  <Lightbulb className="h-4 w-4 text-amber-600" /> {rec.recurring_problem}
                </h3>
                <p className="text-xs text-slate-600">
                  Responsible Department: <strong>{rec.responsible_department}</strong> · Districts:{' '}
                  <strong>{rec.affected_districts.join(', ')}</strong>
                </p>
              </div>
            </div>

            <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
              <div className="rounded-lg bg-slate-50 p-3 text-xs">
                <p className="font-semibold text-slate-600">Likely Service-Delivery Root Cause</p>
                <p className="mt-1 text-slate-800">{rec.likely_root_cause}</p>
              </div>
              <div className="rounded-lg bg-teal-50/70 p-3 text-xs">
                <p className="font-semibold text-teal-900">Suggested Preventive Intervention</p>
                <p className="mt-1 text-slate-800">
                  {rec.modified_intervention || rec.suggested_intervention}
                </p>
              </div>
            </div>

            <div className="mt-3 grid grid-cols-1 gap-3 text-xs md:grid-cols-3">
              <div className="rounded-lg border border-slate-100 p-2.5">
                <span className="font-semibold text-slate-600">Priority Rationale: </span>
                <span className="text-slate-700">{rec.priority_explanation}</span>
              </div>
              <div className="rounded-lg border border-slate-100 p-2.5">
                <span className="font-semibold text-slate-600">Expected Outcome: </span>
                <span className="text-slate-700">{rec.expected_outcome}</span>
              </div>
              <div className="rounded-lg border border-slate-100 p-2.5">
                <span className="font-semibold text-slate-600">Measurable KPI: </span>
                <span className="text-slate-700">{rec.measurable_success_indicator}</span>
              </div>
            </div>

            {rec.officer_notes && (
              <p className="mt-3 rounded bg-slate-100 px-3 py-2 text-xs text-slate-700">
                <strong>Officer Feedback ({rec.updated_by}):</strong> {rec.officer_notes}
              </p>
            )}

            {/* Officer Actions */}
            <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
              <button
                type="button"
                onClick={() => handleDecision(rec.cluster_key, 'accepted', undefined, 'Approved by officer for department execution')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
              >
                <Check className="h-3.5 w-3.5" /> Accept
              </button>
              <button
                type="button"
                onClick={() => {
                  setEditingKey(isEditing ? null : rec.cluster_key);
                  setModifiedText(rec.modified_intervention || rec.suggested_intervention);
                  setNotesText(rec.officer_notes || '');
                }}
                className="inline-flex items-center gap-1.5 rounded-lg border border-sky-300 bg-sky-50 px-3 py-1.5 text-xs font-semibold text-sky-900 hover:bg-sky-100"
              >
                <Edit3 className="h-3.5 w-3.5" /> Modify &amp; Feedback
              </button>
              <button
                type="button"
                onClick={() => handleDecision(rec.cluster_key, 'rejected', undefined, 'Deferred/rejected after local review')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-800 hover:bg-rose-100"
              >
                <X className="h-3.5 w-3.5" /> Reject
              </button>
            </div>

            {isEditing && (
              <div className="mt-3 space-y-2.5 rounded-lg border border-sky-200 bg-sky-50/60 p-3">
                <div>
                  <label htmlFor={`rec-mod-text-${rec.cluster_key}`} className="block text-xs font-semibold text-slate-700">Modified Preventive Intervention</label>
                  <textarea
                    id={`rec-mod-text-${rec.cluster_key}`}
                    rows={2}
                    value={modifiedText}
                    onChange={(e) => setModifiedText(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2 text-xs"
                  />
                </div>
                <div>
                  <label htmlFor={`rec-mod-notes-${rec.cluster_key}`} className="block text-xs font-semibold text-slate-700">Officer Notes / Field Constraints</label>
                  <input
                    id={`rec-mod-notes-${rec.cluster_key}`}
                    type="text"
                    value={notesText}
                    onChange={(e) => setNotesText(e.target.value)}
                    placeholder="e.g., Coordinate with PHE division before valve shutdown"
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => handleDecision(rec.cluster_key, 'modified', modifiedText, notesText)}
                    className="rounded-lg bg-sky-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-800"
                  >
                    Save Modification
                  </button>
                  <button
                    type="button"
                    onClick={() => setEditingKey(null)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-700"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}
