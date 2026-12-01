import type {
  AuditLogItem,
  ClusterOut,
  DashboardPayload,
  DatasetInfo,
  DistrictSummary,
  EarlyWarningAlert,
  GrievanceRecord,
  InterventionItem,
  NearDuplicatePair,
  RecommendationItem,
  RootCauseHypothesis,
} from '../types';

const BASE = '/api';

export function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === 'AbortError';
}

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: options?.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) {
        message = typeof errBody.detail === 'string' ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | number | boolean | undefined>): string {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== '' && v !== false) {
      sp.set(k, String(v));
    }
  });
  const q = sp.toString();
  return q ? `?${q}` : '';
}

export const api = {
  getDashboard(
    params: { department?: string; district?: string; date_from?: string; date_to?: string } = {},
    signal?: AbortSignal,
  ) {
    return requestJson<DashboardPayload>(`${BASE}/dashboard${buildQuery(params)}`, { signal });
  },

  getRadar(
    params: {
      department?: string;
      district?: string;
      similarity_threshold?: number;
      min_cluster_size?: number;
    } = {},
    signal?: AbortSignal,
  ) {
    return requestJson<{
      dataset_id: number;
      dataset_name: string;
      similarity_threshold: number;
      cluster_count: number;
      clusters: ClusterOut[];
      near_duplicate_pairs: NearDuplicatePair[];
      available_departments: string[];
      available_districts: string[];
    }>(`${BASE}/radar${buildQuery(params)}`, { signal });
  },

  getRootCauses(params: { department?: string; district?: string } = {}, signal?: AbortSignal) {
    return requestJson<{
      dataset_id: number;
      dataset_name: string;
      governance_notice: string;
      hypotheses: RootCauseHypothesis[];
      available_departments: string[];
      available_districts: string[];
    }>(`${BASE}/root-causes${buildQuery(params)}`, { signal });
  },

  getGeography(params: { department?: string; district?: string } = {}, signal?: AbortSignal) {
    return requestJson<{
      dataset_id: number;
      dataset_name: string;
      privacy_notice: string;
      districts: DistrictSummary[];
      available_departments: string[];
      available_districts: string[];
    }>(`${BASE}/geography${buildQuery(params)}`, { signal });
  },

  getRecommendations(params: { department?: string; district?: string } = {}) {
    return requestJson<{
      dataset_id: number;
      dataset_name: string;
      recommendations: RecommendationItem[];
      available_departments: string[];
      available_districts: string[];
    }>(`${BASE}/recommendations${buildQuery(params)}`);
  },

  decideRecommendation(
    clusterKey: string,
    payload: {
      decision: 'accepted' | 'rejected' | 'modified';
      modified_intervention?: string;
      officer_notes?: string;
      officer_name: string;
    },
  ) {
    return requestJson(`${BASE}/recommendations/${encodeURIComponent(clusterKey)}/decision`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getInterventions(params: { department?: string; district?: string } = {}) {
    return requestJson<{
      dataset_id: number;
      dataset_name: string;
      methodology_note: string;
      interventions: InterventionItem[];
      available_departments: string[];
      available_districts: string[];
    }>(`${BASE}/interventions${buildQuery(params)}`);
  },

  createIntervention(payload: Record<string, unknown>) {
    return requestJson<InterventionItem>(`${BASE}/interventions`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  updateIntervention(id: number, payload: Record<string, unknown>) {
    return requestJson<InterventionItem>(`${BASE}/interventions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  getWarnings(params: { department?: string; district?: string } = {}) {
    return requestJson<{
      dataset_id: number;
      dataset_name: string;
      alerts: EarlyWarningAlert[];
      available_departments: string[];
      available_districts: string[];
    }>(`${BASE}/warnings${buildQuery(params)}`);
  },

  submitWarningFeedback(
    alertKey: string,
    payload: { status: 'active' | 'acknowledged' | 'resolved' | 'dismissed'; officer_feedback?: string; officer_name: string },
  ) {
    return requestJson(`${BASE}/warnings/${encodeURIComponent(alertKey)}/feedback`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getDatasets() {
    return requestJson<DatasetInfo[]>(`${BASE}/datasets`);
  },

  uploadCsv(file: File, datasetName: string, description: string) {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('dataset_name', datasetName);
    fd.append('description', description);
    return requestJson<{ dataset: DatasetInfo; pii_redacted_count: number; message: string }>(
      `${BASE}/datasets/upload`,
      { method: 'POST', body: fd },
    );
  },

  activateDataset(datasetId: number) {
    return requestJson<DatasetInfo>(`${BASE}/datasets/${datasetId}/activate`, { method: 'POST' });
  },

  resetDemoDataset() {
    return requestJson<DatasetInfo>(`${BASE}/datasets/reset-demo`, { method: 'POST' });
  },

  getGrievances(
    params: {
      department?: string;
      district?: string;
      status?: string;
      language?: string;
      repeat_only?: boolean;
      date_from?: string;
      date_to?: string;
      search?: string;
      limit?: number;
      offset?: number;
    } = {},
    signal?: AbortSignal,
  ) {
    return requestJson<{
      dataset_id: number;
      dataset_name: string;
      total: number;
      items: GrievanceRecord[];
      available_departments: string[];
      available_districts: string[];
    }>(`${BASE}/datasets/grievances${buildQuery(params)}`, { signal });
  },

  exportCsvUrl(params: Record<string, string | boolean | undefined>) {
    return `${BASE}/datasets/export-csv${buildQuery(params)}`;
  },

  getReportsSummary(params: { department?: string; district?: string } = {}) {
    return requestJson<{
      dataset_name: string;
      synthetic_disclaimer: string;
      available_departments?: string[];
      available_districts?: string[];
      metrics: Record<string, number>;
      district_summary: DistrictSummary[];
      markdown_preview: string;
    }>(`${BASE}/reports/summary${buildQuery(params)}`);
  },

  downloadReportUrl(params: { department?: string; district?: string } = {}) {
    return `${BASE}/reports/download${buildQuery(params)}`;
  },

  getAuditLogs(limit = 100) {
    return requestJson<{ logs: AuditLogItem[] }>(`${BASE}/audit-logs?limit=${limit}`);
  },
};
