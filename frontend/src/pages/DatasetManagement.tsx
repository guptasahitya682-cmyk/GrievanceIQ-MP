import { useEffect, useState, type FormEvent } from 'react';
import { Download, RotateCcw, Search, Upload } from 'lucide-react';
import { api, isAbortError } from '../api/client';
import type { DatasetInfo, GrievanceRecord } from '../types';

export function DatasetManagement({ onDatasetChanged }: { onDatasetChanged: () => void }) {
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [records, setRecords] = useState<GrievanceRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [departments, setDepartments] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);

  // Filters
  const [department, setDepartment] = useState('');
  const [district, setDistrict] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [repeatOnly, setRepeatOnly] = useState(false);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [search, setSearch] = useState('');

  // Upload state
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [datasetName, setDatasetName] = useState('');
  const [description, setDescription] = useState('');
  const [uploadMsg, setUploadMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [uploading, setUploading] = useState(false);

  const loadDatasets = () => {
    api.getDatasets().then(setDatasets).catch((err: Error) => setErrorMsg(err.message));
  };

  const loadGrievances = (signal?: AbortSignal) => {
    setErrorMsg('');
    api
      .getGrievances(
        {
          department,
          district,
          status: statusFilter,
          repeat_only: repeatOnly,
          date_from: dateFrom,
          date_to: dateTo,
          search,
          limit: 50,
        },
        signal,
      )
      .then((res) => {
        setRecords(res.items);
        setTotal(res.total);
        setDepartments(res.available_departments);
        setDistricts(res.available_districts);
      })
      .catch((err: unknown) => {
        if (!isAbortError(err)) setErrorMsg((err as Error).message);
      });
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      loadGrievances(controller.signal);
    }, 200);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [department, district, statusFilter, repeatOnly, dateFrom, dateTo, search]);

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!csvFile) {
      setErrorMsg('Please select a .csv file before uploading.');
      return;
    }
    setUploading(true);
    setErrorMsg('');
    setUploadMsg('');
    try {
      const res = await api.uploadCsv(
        csvFile,
        datasetName || csvFile.name.replace(/\.csv$/i, ''),
        description || 'Uploaded CSV dataset (PII redacted on import)',
      );
      setUploadMsg(res.message);
      setCsvFile(null);
      setDatasetName('');
      setDescription('');
      loadDatasets();
      loadGrievances();
      onDatasetChanged();
    } catch (err) {
      setErrorMsg((err as Error).message);
    } finally {
      setUploading(false);
    }
  };

  const handleActivate = async (id: number) => {
    setErrorMsg('');
    setUploadMsg('');
    try {
      const ds = await api.activateDataset(id);
      setUploadMsg(`Switched active dataset to '${ds.name}'. All dashboard charts recalculated.`);
      loadDatasets();
      loadGrievances();
      onDatasetChanged();
    } catch (err) {
      setErrorMsg((err as Error).message);
    }
  };

  const handleResetDemo = async () => {
    setErrorMsg('');
    setUploadMsg('');
    try {
      const ds = await api.resetDemoDataset();
      setUploadMsg(`Restored active dataset to SYNTHETIC DEMO DATA ('${ds.name}').`);
      loadDatasets();
      loadGrievances();
      onDatasetChanged();
    } catch (err) {
      setErrorMsg((err as Error).message);
    }
  };

  const exportUrl = api.exportCsvUrl({
    department,
    district,
    status: statusFilter,
    repeat_only: repeatOnly,
    date_from: dateFrom,
    date_to: dateTo,
    search,
  });

  return (
    <div className="space-y-6">
      {uploadMsg && <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-900">{uploadMsg}</div>}
      {errorMsg && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-800">{errorMsg}</div>}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        {/* Upload Form */}
        <form onSubmit={handleUpload} className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <Upload className="h-4 w-4 text-teal-700" /> Upload Grievance CSV Dataset
          </h3>
          <p className="text-xs text-slate-600">
            Required columns: <code className="rounded bg-slate-100 px-1">complaint_text</code>,{' '}
            <code className="rounded bg-slate-100 px-1">department</code>,{' '}
            <code className="rounded bg-slate-100 px-1">service_category</code>,{' '}
            <code className="rounded bg-slate-100 px-1">district</code>,{' '}
            <code className="rounded bg-slate-100 px-1">created_at</code>. Phone numbers, emails, Aadhaar-like numbers,
            and explicit house numbers are automatically redacted on import.
          </p>
          <div>
            <label htmlFor="csv-file" className="block text-xs font-semibold text-slate-600">CSV File (Max 5 MB, 5,000 rows)</label>
            <input
              id="csv-file"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setCsvFile(e.target.files?.[0] ?? null)}
              className="mt-1 block w-full text-xs text-slate-700 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold hover:file:bg-slate-200"
            />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="ds-name" className="block text-xs font-semibold text-slate-600">Dataset Name</label>
              <input
                id="ds-name"
                type="text"
                value={datasetName}
                onChange={(e) => setDatasetName(e.target.value)}
                placeholder="e.g., Bhopal Ward Audit Nov"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="ds-desc" className="block text-xs font-semibold text-slate-600">Description</label>
              <input
                id="ds-desc"
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Optional notes"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={uploading}
            className="rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
          >
            {uploading ? 'Validating & Redacting...' : 'Upload & Activate Dataset'}
          </button>
        </form>

        {/* Saved Datasets */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Available Datasets</h3>
            <button
              type="button"
              onClick={handleResetDemo}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Restore Synthetic Demo Data
            </button>
          </div>
          <div className="space-y-2.5">
            {datasets.map((ds) => (
              <div
                key={ds.id}
                className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3 text-xs ${
                  ds.is_active ? 'border-teal-400 bg-teal-50/60' : 'border-slate-200 bg-slate-50'
                }`}
              >
                <div>
                  <p className="font-bold text-slate-900">
                    {ds.name}{' '}
                    <span className="ml-1 rounded bg-white px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                      {ds.row_count} rows
                    </span>
                  </p>
                  <p className="text-[11px] text-slate-600">{ds.source_type}</p>
                </div>
                {ds.is_active ? (
                  <span className="rounded-full bg-teal-700 px-2.5 py-1 text-[11px] font-bold text-white">Active</span>
                ) : (
                  <button
                    type="button"
                    onClick={() => handleActivate(ds.id)}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    Activate
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Filter & Search Grievance Records */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-slate-900">Anonymized Grievance Explorer ({total} matching records)</h3>
            <p className="text-xs text-slate-500">Filter by department, district, date, repeat flag, or text search</p>
          </div>
          <a
            href={exportUrl}
            download
            className="inline-flex items-center gap-1.5 rounded-lg bg-civic-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" /> Export Filtered CSV
          </a>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="lg:col-span-2">
            <label htmlFor="ds-search" className="block text-xs font-semibold text-slate-600">Search Text / ID</label>
            <div className="relative mt-1">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                id="ds-search"
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search Hindi or English keywords..."
                className="w-full rounded-lg border border-slate-300 py-1.5 pl-8 pr-3 text-sm"
              />
            </div>
          </div>
          <div>
            <label htmlFor="ds-dept" className="block text-xs font-semibold text-slate-600">Department</label>
            <select id="ds-dept" value={department} onChange={(e) => setDepartment(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm">
              <option value="">All</option>
              {departments.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="ds-dist" className="block text-xs font-semibold text-slate-600">District</label>
            <select id="ds-dist" value={district} onChange={(e) => setDistrict(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm">
              <option value="">All</option>
              {districts.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="ds-status" className="block text-xs font-semibold text-slate-600">Status</label>
            <select id="ds-status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm">
              <option value="">All</option>
              <option value="Open">Open</option>
              <option value="In Progress">In Progress</option>
              <option value="Reopened">Reopened</option>
              <option value="Resolved">Resolved</option>
            </select>
          </div>
          <div className="flex items-end pb-1.5">
            <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700">
              <input
                type="checkbox"
                checked={repeatOnly}
                onChange={(e) => setRepeatOnly(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 accent-teal-600"
              />
              Repeat Only
            </label>
          </div>
        </div>

        <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:w-1/2">
          <div>
            <label htmlFor="ds-from" className="block text-xs font-semibold text-slate-600">From Date</label>
            <input id="ds-from" type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" />
          </div>
          <div>
            <label htmlFor="ds-to" className="block text-xs font-semibold text-slate-600">To Date</label>
            <input id="ds-to" type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" />
          </div>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left font-semibold text-slate-600">
              <tr>
                <th className="px-3 py-2">ID</th>
                <th className="px-3 py-2">Department / Service</th>
                <th className="px-3 py-2">District / Zone</th>
                <th className="px-3 py-2">Narrative (Anonymized)</th>
                <th className="px-3 py-2">Status &amp; Flags</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {records.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="px-3 py-2.5 align-top font-mono font-semibold text-slate-800">
                    {r.complaint_id}
                    <div className="text-[10px] font-normal text-slate-500">{new Date(r.created_at).toLocaleDateString()}</div>
                  </td>
                  <td className="px-3 py-2.5 align-top">
                    <div className="font-semibold text-slate-800">{r.department}</div>
                    <div className="text-slate-500">{r.service_category}</div>
                  </td>
                  <td className="px-3 py-2.5 align-top">
                    <div className="font-semibold text-slate-800">{r.district}</div>
                    <div className="text-slate-500">{r.aggregated_location}</div>
                  </td>
                  <td className="max-w-md px-3 py-2.5 align-top text-slate-700">{r.complaint_text}</td>
                  <td className="px-3 py-2.5 align-top">
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-semibold text-slate-800">{r.status}</span>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {r.repeat_indicator && <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">Repeat</span>}
                      {r.reopened && <span className="rounded bg-rose-100 px-1.5 py-0.5 text-[10px] font-semibold text-rose-800">Reopened</span>}
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-600">{r.language.toUpperCase()}</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
