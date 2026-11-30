"""Pydantic v2 schemas for strict API request/response validation."""

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class DatasetOut(BaseModel):
    id: int
    name: str
    description: str
    source_type: str
    is_active: bool
    row_count: int
    created_at: datetime
    synthetic_disclaimer: str

    model_config = {"from_attributes": True}


class GrievanceOut(BaseModel):
    id: int
    complaint_id: str
    complaint_text: str
    language: str
    department: str
    service_category: str
    district: str
    aggregated_location: str
    created_at: datetime
    status: str
    reopened: bool
    repeat_indicator: bool
    resolution_info: Optional[str] = None
    pii_redacted_count: int = 0

    model_config = {"from_attributes": True}


class SupportingExample(BaseModel):
    complaint_id: str
    complaint_text: str
    language: str
    district: str
    aggregated_location: str
    created_at: datetime
    status: str
    reopened: bool
    similarity_to_centroid: float


class ClusterOut(BaseModel):
    cluster_key: str
    title: str
    department: str
    service_category: str
    districts: List[str]
    primary_district: str
    aggregated_locations: List[str]
    complaint_count: int
    repeat_count: int
    reopened_count: int
    unresolved_count: int
    avg_similarity_score: float
    max_similarity_score: float
    time_period_start: datetime
    time_period_end: datetime
    languages_present: List[str]
    top_terms: List[str]
    examples: List[SupportingExample]
    detection_method: str


class NearDuplicatePair(BaseModel):
    complaint_id_a: str
    complaint_id_b: str
    text_a: str
    text_b: str
    department: str
    district: str
    similarity_score: float
    cross_language_hint: bool


class RootCauseHypothesisOut(BaseModel):
    hypothesis_id: str
    cluster_key: str
    cluster_title: str
    department: str
    service_category: str
    affected_districts: List[str]
    related_complaint_count: int
    time_period_start: datetime
    time_period_end: datetime
    hypothesis_summary: str
    root_cause_category: str
    why_suggested: List[str]
    supporting_evidence: List[SupportingExample]
    confidence_level: Literal["Low", "Moderate", "High"]
    confidence_score: float
    limitations: List[str]
    verification_status: str = "Unverified analytical hypothesis — requires field verification"


class RecommendationOut(BaseModel):
    recommendation_id: str
    cluster_key: str
    recurring_problem: str
    likely_root_cause: str
    suggested_intervention: str
    responsible_department: str
    affected_districts: List[str]
    priority: Literal["Critical", "High", "Medium", "Low"]
    priority_explanation: str
    expected_outcome: str
    measurable_success_indicator: str
    confidence_level: Literal["Low", "Moderate", "High"]
    decision: Literal["pending", "accepted", "rejected", "modified"] = "pending"
    modified_intervention: Optional[str] = None
    officer_notes: Optional[str] = None
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None


class RecommendationDecisionIn(BaseModel):
    decision: Literal["accepted", "rejected", "modified"]
    modified_intervention: Optional[str] = Field(default=None, max_length=1000)
    officer_notes: Optional[str] = Field(default=None, max_length=1000)
    officer_name: str = Field(default="Department Officer", min_length=2, max_length=100)

    @field_validator("modified_intervention")
    @classmethod
    def check_modified_text(cls, value: Optional[str], info) -> Optional[str]:
        if info.data.get("decision") == "modified" and (not value or not value.strip()):
            raise ValueError("Modified intervention text is required when decision is 'modified'.")
        return value.strip() if value else None


class InterventionCreateIn(BaseModel):
    cluster_key: Optional[str] = Field(default=None, max_length=128)
    title: str = Field(min_length=4, max_length=200)
    recurring_problem: str = Field(min_length=4, max_length=300)
    department: str = Field(min_length=2, max_length=120)
    service_category: str = Field(min_length=2, max_length=160)
    district: str = Field(min_length=2, max_length=80)
    target_date: str = Field(min_length=8, max_length=32)
    status: Literal["Planned", "In Progress", "Completed", "On Hold"] = "Planned"
    action_details: str = Field(min_length=5, max_length=2000)
    expected_outcome: str = Field(default="", max_length=1000)
    success_indicator: str = Field(default="", max_length=300)
    baseline_start: datetime
    baseline_end: datetime
    evaluation_start: Optional[datetime] = None
    evaluation_end: Optional[datetime] = None
    officer_name: str = Field(default="Department Officer", min_length=2, max_length=100)


class InterventionUpdateIn(BaseModel):
    status: Optional[Literal["Planned", "In Progress", "Completed", "On Hold"]] = None
    department: Optional[str] = Field(default=None, min_length=2, max_length=120)
    target_date: Optional[str] = Field(default=None, min_length=8, max_length=32)
    completion_notes: Optional[str] = Field(default=None, max_length=2000)
    officer_feedback: Optional[str] = Field(default=None, max_length=1000)
    evaluation_start: Optional[datetime] = None
    evaluation_end: Optional[datetime] = None
    officer_name: str = Field(default="Department Officer", min_length=2, max_length=100)


class TrendPoint(BaseModel):
    period: str
    count: int
    phase: Literal["before", "during", "after"]


class InterventionOut(BaseModel):
    id: int
    dataset_id: int
    cluster_key: Optional[str] = None
    title: str
    recurring_problem: str
    department: str
    service_category: str
    district: str
    target_date: str
    status: str
    action_details: str
    expected_outcome: str
    success_indicator: str
    baseline_start: datetime
    baseline_end: datetime
    evaluation_start: Optional[datetime] = None
    evaluation_end: Optional[datetime] = None
    completion_notes: Optional[str] = None
    officer_feedback: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    before_count: int
    after_count: int
    observed_change_pct: Optional[float] = None
    trend_series: List[TrendPoint]
    comparison_note: str


class EarlyWarningAlertOut(BaseModel):
    alert_key: str
    title: str
    severity: Literal["Critical", "High", "Moderate"]
    alert_type: Literal["Sudden Volume Spike", "Unresolved Recurrence", "Emerging Service Pattern"]
    department: str
    service_category: str
    district: str
    recent_count: int
    baseline_avg: float
    spike_ratio: float
    unresolved_count: int
    explanation: str
    evidence_examples: List[SupportingExample]
    recommended_action: str
    status: Literal["active", "acknowledged", "resolved", "dismissed"] = "active"
    officer_feedback: Optional[str] = None
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None


class AlertFeedbackIn(BaseModel):
    status: Literal["active", "acknowledged", "resolved", "dismissed"]
    officer_feedback: Optional[str] = Field(default=None, max_length=1000)
    officer_name: str = Field(default="Department Officer", min_length=2, max_length=100)


class DistrictSummary(BaseModel):
    district: str
    total_complaints: int
    repeat_complaints: int
    repeat_rate_pct: float
    reopened_complaints: int
    unresolved_complaints: int
    hotspot_score: float
    top_department: str
    top_service: str
    recurring_clusters: int
    zone_breakdown: List[Dict[str, object]]


class AuditLogOut(BaseModel):
    id: int
    dataset_id: Optional[int]
    action_type: str
    entity_type: str
    entity_id: str
    actor: str
    summary: str
    details_json: str
    created_at: datetime

    model_config = {"from_attributes": True}
