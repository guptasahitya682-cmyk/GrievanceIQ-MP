"""Tests for Intervention Impact Tracker before/after logic and Early Warning alerts."""

from app.models import Dataset, Grievance, Intervention
from app.services.intervention_service import enrich_intervention_metrics
from app.services.similarity_engine import analyze_repeat_patterns
from app.services.warning_engine import generate_early_warnings


def test_intervention_before_after_metrics_use_recorded_data(db_session):
    ds = db_session.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    grievances = db_session.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    interventions = db_session.query(Intervention).filter(Intervention.dataset_id == ds.id).all()
    assert len(interventions) >= 1

    enriched = enrich_intervention_metrics(interventions[0], grievances)
    assert enriched.before_count >= 0
    assert enriched.after_count >= 0
    assert len(enriched.trend_series) == 6
    assert "correlation does not establish causation" in enriched.comparison_note.lower()


def test_early_warnings_detect_spikes_and_unresolved_recurrence(db_session):
    ds = db_session.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    grievances = db_session.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    clusters, _ = analyze_repeat_patterns(grievances, similarity_threshold=0.32)
    alerts = generate_early_warnings(db_session, ds.id, grievances, clusters)

    assert len(alerts) >= 2
    for alert in alerts:
        assert alert.explanation
        assert alert.evidence_examples
        assert alert.recommended_action
