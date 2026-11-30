export type PageId =
  | 'dashboard'
  | 'radar'
  | 'root-causes'
  | 'geography'
  | 'recommendations'
  | 'interventions'
  | 'warnings'
  | 'datasets'
  | 'reports'
  | 'methodology';

export interface DatasetInfo {
  id: number;
  name: string;
  description: string;
  source_type: string;
  is_active: boolean;
  row_count: number;
  created_at: string;
  synthetic_disclaimer: string;
}

export interface SupportingExample {
  complaint_id: string;
  complaint_text: string;
  language: string;
  district: string;
  aggregated_location: string;
  created_at: string;
  status: string;
  reopened: boolean;
  similarity_to_centroid: number;
}

export interface ClusterOut {
  cluster_key: string;
  title: string;
  department: string;
  service_category: string;
  districts: string[];
  primary_district: string;
  aggregated_locations: string[];
  complaint_count: number;
  repeat_count: number;
  reopened_count: number;
  unresolved_count: number;
  avg_similarity_score: number;
  max_similarity_score: number;
  time_period_start: string;
  time_period_end: string;
  languages_present: string[];
  top_terms: string[];
  examples: SupportingExample[];
  detection_method: string;
}

export interface NearDuplicatePair {
  complaint_id_a: string;
  complaint_id_b: string;
  text_a: string;
  text_b: string;
  department: string;
  district: string;
  similarity_score: number;
  cross_language_hint: boolean;
}

export interface RootCauseHypothesis {
  hypothesis_id: string;
  cluster_key: string;
  cluster_title: string;
  department: string;
  service_category: string;
  affected_districts: string[];
  related_complaint_count: number;
  time_period_start: string;
  time_period_end: string;
  hypothesis_summary: string;
  root_cause_category: string;
  why_suggested: string[];
  supporting_evidence: SupportingExample[];
  confidence_level: 'Low' | 'Moderate' | 'High';
  confidence_score: number;
  limitations: string[];
  verification_status: string;
}

export interface DistrictSummary {
  district: string;
  total_complaints: number;
  repeat_complaints: number;
  repeat_rate_pct: number;
  reopened_complaints: number;
  unresolved_complaints: number;
  hotspot_score: number;
  top_department: string;
  top_service: string;
  recurring_clusters: number;
  zone_breakdown: Array<{
    zone: string;
    count: number;
    repeat_count: number;
    unresolved_count: number;
    top_service: string;
  }>;
}

export interface RecommendationItem {
  recommendation_id: string;
  cluster_key: string;
  recurring_problem: string;
  likely_root_cause: string;
  suggested_intervention: string;
  responsible_department: string;
  affected_districts: string[];
  priority: 'Critical' | 'High' | 'Medium' | 'Low';
  priority_explanation: string;
  expected_outcome: string;
  measurable_success_indicator: string;
  confidence_level: 'Low' | 'Moderate' | 'High';
  decision: 'pending' | 'accepted' | 'rejected' | 'modified';
  modified_intervention?: string | null;
  officer_notes?: string | null;
  updated_by?: string | null;
  updated_at?: string | null;
}

export interface InterventionItem {
  id: number;
  dataset_id: number;
  cluster_key?: string | null;
  title: string;
  recurring_problem: string;
  department: string;
  service_category: string;
  district: string;
  target_date: string;
  status: 'Planned' | 'In Progress' | 'Completed' | 'On Hold';
  action_details: string;
  expected_outcome: string;
  success_indicator: string;
  baseline_start: string;
  baseline_end: string;
  evaluation_start?: string | null;
  evaluation_end?: string | null;
  completion_notes?: string | null;
  officer_feedback?: string | null;
  created_at: string;
  updated_at: string;
  before_count: number;
  after_count: number;
  observed_change_pct?: number | null;
  trend_series: Array<{ period: string; count: number; phase: 'before' | 'during' | 'after' }>;
  comparison_note: string;
}

export interface EarlyWarningAlert {
  alert_key: string;
  title: string;
  severity: 'Critical' | 'High' | 'Moderate';
  alert_type: 'Sudden Volume Spike' | 'Unresolved Recurrence' | 'Emerging Service Pattern';
  department: string;
  service_category: string;
  district: string;
  recent_count: number;
  baseline_avg: number;
  spike_ratio: number;
  unresolved_count: number;
  explanation: string;
  evidence_examples: SupportingExample[];
  recommended_action: string;
  status: 'active' | 'acknowledged' | 'resolved' | 'dismissed';
  officer_feedback?: string | null;
  updated_by?: string | null;
  updated_at?: string | null;
}

export interface GrievanceRecord {
  id: number;
  complaint_id: string;
  complaint_text: string;
  language: string;
  department: string;
  service_category: string;
  district: string;
  aggregated_location: string;
  created_at: string;
  status: string;
  reopened: boolean;
  repeat_indicator: boolean;
  resolution_info?: string | null;
  pii_redacted_count: number;
}

export interface AuditLogItem {
  id: number;
  dataset_id?: number | null;
  action_type: string;
  entity_type: string;
  entity_id: string;
  actor: string;
  summary: string;
  details_json: string;
  created_at: string;
}

export interface DashboardPayload {
  dataset: {
    id: number;
    name: string;
    source_type: string;
    row_count: number;
    synthetic_disclaimer: string;
  };
  filters_available: {
    departments: string[];
    districts: string[];
  };
  kpis: {
    total_complaints: number;
    repeat_complaints: number;
    repeat_rate_pct: number;
    reopened_complaints: number;
    reopen_rate_pct: number;
    unresolved_complaints: number;
    recurring_clusters: number;
    near_duplicate_pairs: number;
    active_warnings: number;
    interventions_tracked: number;
  };
  weekly_trend: Array<{ week: string; total: number; repeat: number; reopened: number }>;
  department_breakdown: Array<{
    department: string;
    total: number;
    repeat: number;
    reopened: number;
    unresolved: number;
    repeat_rate_pct: number;
  }>;
  language_distribution: Array<{ language: string; count: number }>;
  status_distribution: Array<{ status: string; count: number }>;
  top_clusters: ClusterOut[];
  top_hypotheses: RootCauseHypothesis[];
  top_warnings: EarlyWarningAlert[];
}
