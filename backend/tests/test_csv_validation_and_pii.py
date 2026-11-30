"""Tests for PII redaction, CSV validation, and formula-injection safe export."""

import pytest

from app.models import Grievance
from app.services.csv_service import CSVValidationError, export_grievances_csv, parse_and_validate_csv
from app.services.text_normalizer import redact_pii


def test_pii_redaction_strips_phone_email_aadhaar_and_house():
    raw = "Call me at +91 9876543210 or citizen@example.com, Aadhaar 1234 5678 9012, H. No. 42B."
    cleaned, count = redact_pii(raw)
    assert "9876543210" not in cleaned
    assert "citizen@example.com" not in cleaned
    assert "1234 5678 9012" not in cleaned
    assert "42B" not in cleaned
    assert count == 4


def test_csv_validation_rejects_missing_columns():
    bad_csv = b"complaint_id,district\n1,Bhopal\n"
    with pytest.raises(CSVValidationError, match="Missing required CSV column"):
        parse_and_validate_csv(bad_csv, max_bytes=1024 * 1024, max_rows=100)


def test_csv_validation_rejects_invalid_date():
    bad_csv = (
        b"complaint_text,department,service_category,district,created_at\n"
        b"Water pressure very low in ward,Water Supply,Piped Water,Bhopal,not-a-date\n"
    )
    with pytest.raises(CSVValidationError, match="Unrecognized created_at"):
        parse_and_validate_csv(bad_csv, max_bytes=1024 * 1024, max_rows=100)


def test_csv_upload_parses_and_redacts_pii():
    good_csv = (
        "complaint_text,department,service_category,district,created_at,status,reopened,repeat_indicator\n"
        "\"Water dirty near ward 5 contact 9826012345\",Water Supply,Piped Water,Bhopal,2026-11-10T09:00:00Z,Reopened,true,true\n"
    ).encode("utf-8")
    records, redactions = parse_and_validate_csv(good_csv, max_bytes=1024 * 1024, max_rows=100)
    assert len(records) == 1
    assert redactions == 1
    assert "9826012345" not in records[0]["complaint_text"]
    assert records[0]["reopened"] is True


def test_csv_export_neutralizes_formula_injection():
    from datetime import datetime, timezone

    g = Grievance(
        dataset_id=1,
        complaint_id="C-1",
        complaint_text="=CMD|'/C calc'!A0",
        language="en",
        department="Water Supply",
        service_category="Pipeline",
        district="Bhopal",
        aggregated_location="Zone-1",
        created_at=datetime(2026, 11, 1, tzinfo=timezone.utc),
        status="Open",
        reopened=False,
        repeat_indicator=False,
    )
    exported = export_grievances_csv([g])
    assert "'=CMD" in exported
