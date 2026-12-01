"""End-to-end FastAPI endpoint tests covering all modules, CSV upload/export, and audit log."""

def test_health_and_dashboard_endpoints(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    data = dash.json()
    assert data["kpis"]["total_complaints"] >= 120
    assert data["kpis"]["recurring_clusters"] >= 5
    assert "SYNTHETIC DEMO DATA" in data["dataset"]["synthetic_disclaimer"]


def test_radar_root_causes_and_geography_endpoints(client):
    radar = client.get("/api/radar")
    assert radar.status_code == 200
    assert radar.json()["cluster_count"] >= 5

    rc = client.get("/api/root-causes")
    assert rc.status_code == 200
    assert len(rc.json()["hypotheses"]) >= 5

    geo = client.get("/api/geography")
    assert geo.status_code == 200
    districts = geo.json()["districts"]
    assert 3 <= len(districts) <= 5


def test_recommendation_decision_and_intervention_lifecycle(client):
    recs = client.get("/api/recommendations").json()["recommendations"]
    cluster_key = recs[0]["cluster_key"]

    resp = client.post(
        f"/api/recommendations/{cluster_key}/decision",
        json={
            "decision": "modified",
            "modified_intervention": "Add daily tail-end pressure logging + valve check",
            "officer_notes": "Approved for Zone-3 pilot",
            "officer_name": "Executive Engineer PHE",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["decision"] == "modified"

    # Create a new intervention and update its status
    create_resp = client.post(
        "/api/interventions",
        json={
            "cluster_key": cluster_key,
            "title": "Pilot Feeder Valve Balancing",
            "recurring_problem": "Morning low pressure in Zone-3",
            "department": "Water Supply",
            "service_category": "Piped Water Supply & Pressure",
            "district": "Bhopal",
            "target_date": "2026-12-10",
            "status": "Planned",
            "action_details": "Inspect booster schedules and flush dead-end mains.",
            "expected_outcome": "Fewer morning low-pressure complaints",
            "success_indicator": "Repeat rate < 25%",
            "baseline_start": "2026-09-15T00:00:00Z",
            "baseline_end": "2026-10-20T00:00:00Z",
            "evaluation_start": "2026-10-21T00:00:00Z",
            "evaluation_end": "2026-11-30T00:00:00Z",
            "officer_name": "Executive Engineer PHE",
        },
    )
    assert create_resp.status_code == 201
    created_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/api/interventions/{created_id}",
        json={
            "status": "Completed",
            "completion_notes": "Completed valve balancing across 3 sub-zones.",
            "officer_name": "Executive Engineer PHE",
        },
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "Completed"

    logs = client.get("/api/audit-logs").json()["logs"]
    action_types = {l["action_type"] for l in logs}
    assert "RECOMMENDATION_DECISION" in action_types
    assert "INTERVENTION_CREATED" in action_types
    assert "INTERVENTION_UPDATED" in action_types


def test_warning_feedback_and_report_download(client):
    warnings = client.get("/api/warnings").json()["alerts"]
    assert len(warnings) >= 1
    key = warnings[0]["alert_key"]

    fb_resp = client.post(
        f"/api/warnings/{key}/feedback",
        json={"status": "acknowledged", "officer_feedback": "Field crew dispatched.", "officer_name": "Nodal Officer"},
    )
    assert fb_resp.status_code == 200
    assert fb_resp.json()["status"] == "acknowledged"

    dl_resp = client.get("/api/reports/download")
    assert dl_resp.status_code == 200
    assert "GrievanceIQ MP" in dl_resp.text


def test_csv_upload_updates_dashboard_metrics_and_export(client):
    csv_content = (
        "complaint_id,complaint_text,language,department,service_category,district,aggregated_location,created_at,status,reopened,repeat_indicator\n"
        "UP-1,Transformer tripping every evening in Zone 1,en,Electricity,Distribution Transformer,Indore,Zone 1,2026-11-01T18:00:00Z,Open,false,true\n"
        "UP-2,Transformer tripping every evening in Zone 1 repeatedly,en,Electricity,Distribution Transformer,Indore,Zone 1,2026-11-02T19:00:00Z,Reopened,true,true\n"
        "UP-3,Evening voltage drop and transformer tripping in Zone 1,en,Electricity,Distribution Transformer,Indore,Zone 1,2026-11-03T20:00:00Z,Open,false,true\n"
        "UP-4,Water supply pressure low in Bhopal Sector 2,en,Water Supply,Piped Water,Bhopal,Sector 2,2026-11-04T08:00:00Z,Resolved,false,false\n"
    )
    upload_resp = client.post(
        "/api/datasets/upload",
        files={"file": ("custom_test.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"dataset_name": "Custom Upload Test", "description": "Testing live metric recalculation"},
    )
    assert upload_resp.status_code == 200
    assert upload_resp.json()["dataset"]["row_count"] == 4

    dash = client.get("/api/dashboard").json()
    assert dash["kpis"]["total_complaints"] == 4
    assert dash["kpis"]["recurring_clusters"] == 1

    export_resp = client.get("/api/datasets/export-csv")
    assert export_resp.status_code == 200
    assert "UP-1" in export_resp.text

    # Restore demo dataset
    reset_resp = client.post("/api/datasets/reset-demo")
    assert reset_resp.status_code == 200
    assert client.get("/api/dashboard").json()["kpis"]["total_complaints"] >= 120


def test_report_summary_and_district_cluster_consistency(client):
    summary = client.get("/api/reports/summary").json()
    metrics = summary["metrics"]
    districts = {d["district"]: d for d in summary["district_summary"]}

    assert sum(d["total_complaints"] for d in districts.values()) == metrics["total_records"]
    assert sum(d["repeat_complaints"] for d in districts.values()) == metrics["repeat_complaints"]
    assert sum(d["reopened_complaints"] for d in districts.values()) == metrics["reopened_complaints"]
    assert sum(d["unresolved_complaints"] for d in districts.values()) == metrics["unresolved_complaints"]

    radar = client.get("/api/radar").json()
    for cluster in radar["clusters"]:
        if len(cluster["districts"]) == 1:
            dist = districts[cluster["primary_district"]]
            assert cluster["complaint_count"] <= dist["total_complaints"]
            assert cluster["unresolved_count"] <= dist["unresolved_complaints"]
            assert cluster["reopened_count"] <= dist["reopened_complaints"]

    warnings = client.get("/api/warnings").json()["alerts"]
    for alert in warnings:
        if alert["district"] in districts:
            dist = districts[alert["district"]]
            assert alert["unresolved_count"] <= dist["unresolved_complaints"]
            assert alert["recent_count"] <= dist["total_complaints"]

    bhopal_report = client.get("/api/reports/summary?district=Bhopal").json()
    assert bhopal_report["metrics"]["total_records"] == districts["Bhopal"]["total_complaints"]
    assert bhopal_report["metrics"]["unresolved_complaints"] == districts["Bhopal"]["unresolved_complaints"]

    # Hotspot scores should meaningfully differentiate districts rather than saturating at 100.0
    scores = [d["hotspot_score"] for d in districts.values()]
    assert len(set(scores)) >= 4
    assert max(scores) < 100.0

    # Inverted date ranges should return a clear 400 validation error
    bad_dates = client.get("/api/dashboard?date_from=2026-11-20&date_to=2026-11-01")
    assert bad_dates.status_code == 400
    assert "date_to" in bad_dates.json()["detail"]

