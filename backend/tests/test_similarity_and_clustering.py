"""Tests for bilingual normalization, near-duplicate detection, and recurring clusters."""

from datetime import datetime, timezone

from app.models import Grievance
from app.services.similarity_engine import analyze_repeat_patterns
from app.services.synthetic_data import generate_synthetic_records
from app.services.text_normalizer import normalize_bilingual_text


def test_bilingual_normalization_bridges_hindi_and_english():
    hi_norm = normalize_bilingual_text("कोलार ज़ोन में नल का पानी कम दबाव से आ रहा है")
    en_norm = normalize_bilingual_text("Low water pressure in tap pipeline at Kolar zone")
    assert "water" in hi_norm
    assert "pressure" in hi_norm
    assert "water" in en_norm
    assert "pressure" in en_norm


def test_near_duplicate_and_cluster_detection():
    now = datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)
    sample = [
        Grievance(
            dataset_id=1,
            complaint_id="T-1",
            complaint_text="Morning water supply pressure is very low in Kolar Zone-3 pipeline.",
            language="en",
            department="Water Supply",
            service_category="Piped Water Supply & Pressure",
            district="Bhopal",
            aggregated_location="Kolar Zone-3 (Aggregated)",
            created_at=now,
            status="Open",
            reopened=False,
            repeat_indicator=True,
        ),
        Grievance(
            dataset_id=1,
            complaint_id="T-2",
            complaint_text="Morning water supply pressure is extremely low in Kolar Zone-3 pipeline.",
            language="en",
            department="Water Supply",
            service_category="Piped Water Supply & Pressure",
            district="Bhopal",
            aggregated_location="Kolar Zone-3 (Aggregated)",
            created_at=now,
            status="Reopened",
            reopened=True,
            repeat_indicator=True,
        ),
        Grievance(
            dataset_id=1,
            complaint_id="T-3",
            complaint_text="कोलार ज़ोन-3 में सुबह नल का पानी बहुत कम दबाव से आ रहा है।",
            language="hi",
            department="Water Supply",
            service_category="Piped Water Supply & Pressure",
            district="Bhopal",
            aggregated_location="Kolar Zone-3 (Aggregated)",
            created_at=now,
            status="Open",
            reopened=False,
            repeat_indicator=True,
        ),
    ]
    clusters, pairs = analyze_repeat_patterns(sample, similarity_threshold=0.28, min_cluster_size=3)
    assert len(clusters) == 1
    assert clusters[0].complaint_count == 3
    assert clusters[0].reopened_count == 1
    assert len(pairs) >= 1
    assert pairs[0].similarity_score > 0.7


def test_synthetic_corpus_produces_multiple_recurring_clusters():
    records = generate_synthetic_records()
    assert len(records) >= 120
    grievances = [Grievance(dataset_id=1, **r) for r in records]
    clusters, pairs = analyze_repeat_patterns(grievances, similarity_threshold=0.32, min_cluster_size=3)
    assert len(clusters) >= 5
    assert len(pairs) >= 3
    departments = {c.department for c in clusters}
    assert "Water Supply" in departments
    assert "Electricity" in departments


def test_token_boundary_prevents_false_hindi_substring_bridging():
    from app.services.similarity_engine import invalidate_similarity_cache

    invalidate_similarity_cache()
    # "चैनल" contains "नल" as a substring, so it must NOT trigger "tap water"
    norm_channel = normalize_bilingual_text("टीवी चैनल सिग्नल खराब है")
    assert "tap" not in norm_channel
    assert "water" not in norm_channel

    norm_dirty = normalize_bilingual_text("दूषित और बदबूदार पानी आ रहा है")
    assert "contaminated" in norm_dirty
    assert "water" in norm_dirty
