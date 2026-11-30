"""Tests for Root Cause Explorer hypotheses and Prevention Recommendation Engine."""

from app.models import Dataset, Grievance
from app.services.recommendation_engine import build_recommendations
from app.services.root_cause_engine import generate_root_cause_hypotheses
from app.services.similarity_engine import analyze_repeat_patterns


def test_root_cause_hypotheses_have_evidence_confidence_and_limitations(db_session):
    ds = db_session.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    rows = db_session.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    clusters, _ = analyze_repeat_patterns(rows, similarity_threshold=0.32)
    hypotheses = generate_root_cause_hypotheses(clusters)

    assert len(hypotheses) >= 5
    for hyp in hypotheses:
        assert hyp.supporting_evidence, "Each hypothesis must show supporting complaint evidence"
        assert hyp.why_suggested, "Each hypothesis must explain why it was suggested"
        assert hyp.limitations, "Each hypothesis must disclose analytical limitations"
        assert "Unverified" in hyp.verification_status
        assert hyp.confidence_level in ("Low", "Moderate", "High")
        assert 0.0 < hyp.confidence_score <= 1.0


def test_recommendations_map_from_hypotheses(db_session):
    ds = db_session.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    rows = db_session.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    clusters, _ = analyze_repeat_patterns(rows, similarity_threshold=0.32)
    hypotheses = generate_root_cause_hypotheses(clusters)
    recs = build_recommendations(db_session, ds.id, hypotheses)

    assert len(recs) == len(hypotheses)
    for rec in recs:
        assert rec.suggested_intervention
        assert rec.measurable_success_indicator
        assert rec.expected_outcome
        assert rec.priority in ("Critical", "High", "Medium", "Low")
        assert rec.decision == "pending"
