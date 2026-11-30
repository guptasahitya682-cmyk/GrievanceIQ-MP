import { useEffect, useState, type FormEvent } from 'react';
import { CheckSquare, Plus, TrendingDown } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import type { InterventionItem } from '../types';

export function InterventionTracker({ refreshSignal }: { refreshSignal: number }) {
  const [items, setItems] = useState<InterventionItem[]>([]);
  const [departments, setDepartments] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [methodologyNote, setMethodologyNote] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusMsg, setStatusMsg] = useState('');

  // New intervention form state
  const [title, setTitle] = useState('');
  const [recurringProblem, setRecurringProblem] = useState('');
  const [department, setDepartment] = useState('Water Supply');
  const [serviceCategory, setServiceCategory] = useState('Piped Water Supply & Pressure');
  const [district, setDistrict] = useState('Bhopal');
  const [targetDate, setTargetDate] = useState('2026-12-15');
  const [actionDetails, setActionDetails] = useState('');
  const [successIndicator, setSuccessIndicator] = useState('>= 40% reduction in repeat grievances over 30 days');
  const [baselineStart, setBaselineStart] = useState('2026-09-15');
  const [baselineEnd, setBaselineEnd] = useState('2026-10-25');
  const [evalStart, setEvalStart] = useState('2026-10-26');
  const [evalEnd, setEvalEnd] = useState('2026-11-30');

  const loadData = () => {
    setLoading(true);
    api
      .getInterventions()
      .then((res) => {
        setItems(res.interventions);
        setDepartments(res.available_departments);
        setDistricts(res.available_districts);
        setMethodologyNote(res.methodology_note);
        if (res.available_departments.length && !res.available_departments.includes(department)) {
          setDepartment(res.available_departments[0]);
        }
        if (res.available_districts.length && !res.available_districts.includes(district)) {
          setDistrict(res.available_districts[0]);
        }
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refreshSignal]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setStatusMsg('');
    try {
      await api.createIntervention({
        title,
        recurring_problem: recurringProblem,
        department,
        service_category: serviceCategory,
        district,
        target_date: targetDate,
        status: 'Planned',
        action_details: actionDetails,
        expected_outcome: 'Prevent repeat complaints by addressing underlying service delivery root cause.',
        success_indicator: successIndicator,
        baseline_start: `${baselineStart}T00:00:00Z`,
        baseline_end: `${baselineEnd}T23:59:59Z`,
        evaluation_start: `${evalStart}T00:00:00Z`,
        evaluation_end: `${evalEnd}T23:59:59Z`,
        officer_name: 'Department Nodal Officer',
      });
      setTitle('');
      setRecurringProblem('');
      setActionDetails('');
      setShowForm(false);
      setStatusMsg('Preventive intervention recorded and compared against dataset complaint timeline.');
      loadData();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const handleUpdate = async (
    id: number,
    status: InterventionItem['status'],
    completionNotes: string,
    officerFeedback: string,
  ) => {
    setError('');
    setStatusMsg('');
    try {
      await api.updateIntervention(id, {
        status,
        completion_notes: completionNotes,
        officer_feedback: officerFeedback,
        officer_name: 'Department Nodal Officer',
      });
      setStatusMsg(`Updated intervention #${id} status to '${status}'.`);
      loadData();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Before-and-After Preventive Action Tracking</h3>
          <p className="text-xs text-slate-600">{methodologyNote}</p>
        </div>
        <button
          type="button"
          onClick={() => setShowForm((s) => !s)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-700"
        >
          <Plus className="h-4 w-4" /> {showForm ? 'Close Form' : 'New Intervention'}
        </button>
      </div>

      {statusMsg && <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-900">{statusMsg}</div>}
      {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">{error}</div>}

      {showForm && (
        <form onSubmit={handleCreate} className="space-y-3 rounded-xl border border-teal-200 bg-white p-5 shadow-sm">
          <h4 className="text-sm font-bold text-slate-900">Create Preventive Intervention Record</h4>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            <div>
              <label htmlFor="int-create-title" className="block text-xs font-semibold text-slate-600">Intervention Title *</label>
              <input
                id="int-create-title"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Feeder Load Balancing in Vijay Nagar"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="int-create-target-date" className="block text-xs font-semibold text-slate-600">Target Completion Date *</label>
              <input
                id="int-create-target-date"
                required
                type="date"
                value={targetDate}
                onChange={(e) => setTargetDate(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="int-create-dept" className="block text-xs font-semibold text-slate-600">Department *</label>
              <select
                id="int-create-dept"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {(departments.length ? departments : ['Water Supply', 'Electricity', 'Road Maintenance', 'Public Service Certificates', 'Municipal Services']).map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="int-create-dist" className="block text-xs font-semibold text-slate-600">District *</label>
              <select
                id="int-create-dist"
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {(districts.length ? districts : ['Bhopal', 'Indore', 'Jabalpur', 'Gwalior', 'Ujjain']).map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="int-create-service" className="block text-xs font-semibold text-slate-600">Service Category *</label>
              <input
                id="int-create-service"
                required
                value={serviceCategory}
                onChange={(e) => setServiceCategory(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="int-create-kpi" className="block text-xs font-semibold text-slate-600">Measurable Success Indicator</label>
              <input
                id="int-create-kpi"
                value={successIndicator}
                onChange={(e) => setSuccessIndicator(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <div>
              <label htmlFor="int-create-base-start" className="block text-xs font-semibold text-slate-600">Baseline From</label>
              <input id="int-create-base-start" type="date" value={baselineStart} onChange={(e) => setBaselineStart(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" />
            </div>
            <div>
              <label htmlFor="int-create-base-end" className="block text-xs font-semibold text-slate-600">Baseline To</label>
              <input id="int-create-base-end" type="date" value={baselineEnd} onChange={(e) => setBaselineEnd(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" />
            </div>
            <div>
              <label htmlFor="int-create-eval-start" className="block text-xs font-semibold text-slate-600">Follow-up From</label>
              <input id="int-create-eval-start" type="date" value={evalStart} onChange={(e) => setEvalStart(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" />
            </div>
            <div>
              <label htmlFor="int-create-eval-end" className="block text-xs font-semibold text-slate-600">Follow-up To</label>
              <input id="int-create-eval-end" type="date" value={evalEnd} onChange={(e) => setEvalEnd(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" />
            </div>
          </div>

          <div>
            <label htmlFor="int-create-problem" className="block text-xs font-semibold text-slate-600">Recurring Problem Addressed *</label>
            <input
              id="int-create-problem"
              required
              value={recurringProblem}
              onChange={(e) => setRecurringProblem(e.target.value)}
              placeholder="Describe the recurring grievance cluster"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="int-create-action" className="block text-xs font-semibold text-slate-600">Preventive Action Plan *</label>
            <textarea
              id="int-create-action"
              required
              rows={2}
              value={actionDetails}
              onChange={(e) => setActionDetails(e.target.value)}
              placeholder="Specific engineering, workflow, or SOP intervention..."
              className="mt-1 w-full rounded-lg border border-slate-300 p-2 text-sm"
            />
          </div>
          <button
            type="submit"
            className="rounded-lg bg-civic-navy px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Save Intervention Record
          </button>
        </form>
      )}

      {loading && <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">Loading intervention comparisons...</div>}

      {!loading && items.map((item) => (
        <InterventionCard key={item.id} item={item} onUpdate={handleUpdate} />
      ))}
    </div>
  );
}

function InterventionCard({
  item,
  onUpdate,
}: {
  item: InterventionItem;
  onUpdate: (id: number, status: InterventionItem['status'], completionNotes: string, officerFeedback: string) => Promise<void>;
}) {
  const [status, setStatus] = useState<InterventionItem['status']>(item.status);
  const [notes, setNotes] = useState(item.completion_notes || '');
  const [feedback, setFeedback] = useState(item.officer_feedback || '');

  const deltaColor =
    item.observed_change_pct === null || item.observed_change_pct === undefined
      ? 'text-slate-700'
      : item.observed_change_pct < 0
      ? 'text-emerald-700'
      : 'text-rose-700';

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700">
              INT-{item.id}
            </span>
            <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-800">
              {item.status}
            </span>
            <span className="text-xs text-slate-500">Target: {item.target_date}</span>
          </div>
          <h4 className="mt-2 flex items-center gap-1.5 text-base font-bold text-slate-900">
            <CheckSquare className="h-4 w-4 text-teal-700" /> {item.title}
          </h4>
          <p className="text-xs text-slate-600">
            {item.department} · {item.service_category} · <strong>{item.district}</strong>
          </p>
        </div>

        <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-2 text-center">
          <div>
            <p className="text-[11px] text-slate-500">Before</p>
            <p className="text-lg font-bold text-slate-900">{item.before_count}</p>
          </div>
          <TrendingDown className="h-4 w-4 text-slate-400" />
          <div>
            <p className="text-[11px] text-slate-500">After</p>
            <p className="text-lg font-bold text-slate-900">{item.after_count}</p>
          </div>
          <div className="border-l border-slate-200 pl-3">
            <p className="text-[11px] text-slate-500">Observed Change</p>
            <p className={`text-sm font-bold ${deltaColor}`}>
              {item.observed_change_pct !== null && item.observed_change_pct !== undefined
                ? `${item.observed_change_pct > 0 ? '+' : ''}${item.observed_change_pct}%`
                : 'N/A'}
            </p>
          </div>
        </div>
      </div>

      <p className="mt-3 text-xs text-slate-700">
        <strong>Action Plan:</strong> {item.action_details}
      </p>
      {item.success_indicator && (
        <p className="mt-1 text-xs text-slate-600">
          <strong>Success Indicator:</strong> {item.success_indicator}
        </p>
      )}

      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
          <p className="mb-2 text-xs font-semibold text-slate-700">Recorded Complaint Trend (Before vs. Follow-up)</p>
          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={item.trend_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="count" name="Complaints" radius={[4, 4, 0, 0]}>
                  {item.trend_series.map((pt, idx) => (
                    <Cell
                      key={idx}
                      fill={pt.phase === 'before' ? '#64748b' : pt.phase === 'during' ? '#d97706' : '#0d9488'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-1.5 text-[11px] italic text-slate-500">{item.comparison_note}</p>
        </div>

        <div className="space-y-2.5 rounded-lg border border-slate-200 p-3">
          <p className="text-xs font-bold text-slate-700">Update Status &amp; Officer Verification</p>
          <div>
            <label htmlFor={`int-status-${item.id}`} className="block text-[11px] font-semibold text-slate-600">Status</label>
            <select
              id={`int-status-${item.id}`}
              value={status}
              onChange={(e) => setStatus(e.target.value as InterventionItem['status'])}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="Planned">Planned</option>
              <option value="In Progress">In Progress</option>
              <option value="Completed">Completed</option>
              <option value="On Hold">On Hold</option>
            </select>
          </div>
          <div>
            <label htmlFor={`int-notes-${item.id}`} className="block text-[11px] font-semibold text-slate-600">Completion Notes</label>
            <input
              id={`int-notes-${item.id}`}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Field work / SOP deployment notes"
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
            />
          </div>
          <div>
            <label htmlFor={`int-feedback-${item.id}`} className="block text-[11px] font-semibold text-slate-600">Officer Feedback</label>
            <input
              id={`int-feedback-${item.id}`}
              value={feedback}
              onChange={(e) => setFeedback(e.target.value)}
              placeholder="Observed effectiveness or blockers"
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
            />
          </div>
          <button
            type="button"
            onClick={() => onUpdate(item.id, status, notes, feedback)}
            className="rounded-lg bg-civic-navy px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Save Intervention Update
          </button>
        </div>
      </div>
    </article>
  );
}
