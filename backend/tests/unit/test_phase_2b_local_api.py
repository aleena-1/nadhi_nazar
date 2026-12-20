"""Phase 2B integration tests for the local FastAPI entrypoint."""

from fastapi.testclient import TestClient

from nadhinazar.local_api import create_app


def test_local_fastapi_end_to_end_workflow_and_cors() -> None:
    client = TestClient(create_app())

    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["storage_mode"] == "in_memory"

    # CORS check for Vite dev server
    loc_res = client.get(
        "/api/v1/localities",
        headers={"Origin": "http://localhost:5173"},
    )
    assert loc_res.status_code == 200
    assert loc_res.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert loc_res.json()["count"] >= 4

    upload_preflight = client.options(
        "/api/v1/evidence/upload",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert upload_preflight.status_code == 200
    assert "PUT" in upload_preflight.headers.get("access-control-allow-methods", "")

    # 3 distinct residents submit reports in the same locality -> suspected Advisory
    incident_id = ""
    for idx in range(1, 4):
        resp = client.post(
            "/api/v1/reports",
            json={
                "locality_id": "WARD-172#GANDHI-NAGAR-3M",
                "category": "turbidity",
                "summary": f"Silt observed at tap #{idx}",
                "resident_token": f"fastapi-resident-{idx}",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["duplicate_suppressed"] is False
        incident_id = data["incident"]["id"]

    # Duplicate submission from resident-1 must be suppressed and not inflate corroboration_count
    dup = client.post(
        "/api/v1/reports",
        json={
            "locality_id": "WARD-172#GANDHI-NAGAR-3M",
            "category": "turbidity",
            "summary": "Repeating same report",
            "resident_token": "fastapi-resident-1",
        },
    )
    assert dup.status_code == 200
    dup_data = dup.json()
    assert dup_data["duplicate_suppressed"] is True
    assert dup_data["incident"]["corroboration_count"] == 3
    assert dup_data["incident"]["verification_status"] == "suspected"

    # List incidents
    list_res = client.get("/api/v1/incidents", params={"severity": "advisory"})
    assert list_res.status_code == 200
    items = list_res.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == incident_id
    assert items[0]["corroboration_count"] == 3
    assert items[0]["verification_status"] == "suspected"
    assert len(items[0]["detection_reasons"]) >= 2

    # Fetch incident detail & history
    detail = client.get(f"/api/v1/incidents/{incident_id}")
    assert detail.status_code == 200
    detail_json = detail.json()
    assert detail_json["incident"]["id"] == incident_id
    assert len(detail_json["history"]) == 2


def test_local_fastapi_error_contract_for_report_and_incident_requests() -> None:
    client = TestClient(create_app())

    unknown_locality = client.post(
        "/api/v1/reports",
        json={
            "locality_id": "WARD-999#UNKNOWN",
            "category": "turbidity",
            "summary": "Cloudy water observed at the tap.",
            "resident_token": "error-case-resident",
        },
    )
    assert unknown_locality.status_code == 404
    assert unknown_locality.json()["error"] == "not_found"

    invalid_report = client.post(
        "/api/v1/reports",
        json={
            "locality_id": "WARD-172#GANDHI-NAGAR-3M",
            "category": "not-a-category",
            "summary": "no",
            "resident_token": "x",
        },
    )
    assert invalid_report.status_code == 422
    assert invalid_report.json()["detail"]

    invalid_severity = client.get(
        "/api/v1/incidents", params={"severity": "not-a-severity"}
    )
    assert invalid_severity.status_code == 400
    assert invalid_severity.json() == {
        "error": "invalid_input",
        "message": "Invalid severity 'not-a-severity'.",
    }

    missing_incident = client.get("/api/v1/incidents/NN-DOES-NOT-EXIST")
    assert missing_incident.status_code == 404
    assert missing_incident.json()["error"] == "not_found"


def test_local_demo_seed_and_evidence_upload() -> None:
    client = TestClient(create_app())

    seeded = client.post("/api/v1/demo/seed")
    assert seeded.status_code == 200
    assert len(seeded.json()["reports"]) == 3
    seeded_again = client.post("/api/v1/demo/seed")
    assert seeded_again.status_code == 200
    assert seeded_again.json()["reports"] == seeded.json()["reports"]
    reports = client.get(
        "/api/v1/reports",
        params={"locality_id": "WARD-172#GANDHI-NAGAR-3M", "category": "turbidity"},
    )
    assert reports.status_code == 200
    assert reports.json()["count"] == 3

    presign = client.post(
        "/api/v1/evidence/presign",
        json={
            "locality_id": "WARD-172#GANDHI-NAGAR-3M",
            "content_type": "image/jpeg",
            "size_bytes": 4,
        },
    )
    assert presign.status_code == 200
    upload_url = presign.json()["upload_url"]
    upload = client.put(upload_url, content=b"demo")
    assert upload.status_code == 200
    assert upload.json()["status"] == "uploaded"
