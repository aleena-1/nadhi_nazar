"""Phase D unit tests for incident retrieval, status updates, and Direct Lambda handlers."""

import json
from datetime import datetime, timedelta, timezone

from nadhinazar.adapters.memory_repo import (
    InMemoryEvidenceStorage,
    InMemoryIncidentRepository,
    InMemoryLocalityRepository,
    InMemoryNotificationPublisher,
    InMemoryReportRepository,
)
from nadhinazar.config import AppConfig
from nadhinazar.handlers.evidence import make_presign_evidence_handler
from nadhinazar.handlers.health import health_handler, make_list_localities_handler
from nadhinazar.handlers.incidents import (
    make_detect_incidents_handler,
    make_get_incident_detail_handler,
    make_list_incidents_handler,
    make_update_incident_status_handler,
)
from nadhinazar.handlers.reports import (
    make_create_report_handler,
    make_list_reports_handler,
)
from nadhinazar.services.evidence_service import EvidenceService
from nadhinazar.services.incident_detection_service import IncidentDetectionService
from nadhinazar.services.incident_service import IncidentService
from nadhinazar.services.report_service import ReportService


def _build_lambda_handlers():
    config = AppConfig(resident_hash_salt="handler-salt")
    localities = InMemoryLocalityRepository()
    reports = InMemoryReportRepository()
    incidents = InMemoryIncidentRepository()
    notifier = InMemoryNotificationPublisher()
    evidence_storage = InMemoryEvidenceStorage()

    detector = IncidentDetectionService(
        config=config,
        locality_repo=localities,
        report_repo=reports,
        incident_repo=incidents,
        notifier=notifier,
    )
    report_svc = ReportService(
        config=config,
        locality_repo=localities,
        report_repo=reports,
        incident_detector=detector,
    )
    incident_svc = IncidentService(
        locality_repo=localities,
        incident_repo=incidents,
        notifier=notifier,
    )
    evidence_svc = EvidenceService(
        config=config,
        locality_repo=localities,
        evidence_storage=evidence_storage,
    )

    return {
        "config": config,
        "notifier": notifier,
        "health": lambda ev: health_handler(ev, config=config),
        "localities": make_list_localities_handler(incident_svc, config),
        "create_report": make_create_report_handler(report_svc, config),
        "list_reports": make_list_reports_handler(report_svc, config),
        "detect": make_detect_incidents_handler(detector, config),
        "list_incidents": make_list_incidents_handler(incident_svc, config),
        "get_incident": make_get_incident_detail_handler(incident_svc, config),
        "update_status": make_update_incident_status_handler(incident_svc, config),
        "presign": make_presign_evidence_handler(evidence_svc, config),
    }


def test_lambda_handlers_end_to_end_with_in_memory_backend() -> None:
    handlers = _build_lambda_handlers()

    health_res = handlers["health"]({})
    assert health_res["statusCode"] == 200
    assert json.loads(health_res["body"])["status"] == "ok"

    loc_res = handlers["localities"]({})
    assert loc_res["statusCode"] == 200
    assert json.loads(loc_res["body"])["count"] >= 4

    presign_res = handlers["presign"](
        {
            "body": json.dumps(
                {
                    "locality_id": "WARD-172#GANDHI-NAGAR-3M",
                    "content_type": "image/png",
                    "size_bytes": 120_000,
                }
            )
        }
    )
    assert presign_res["statusCode"] == 200
    s3_key = json.loads(presign_res["body"])["s3_key"]

    base_time = datetime(2026, 12, 18, 8, 0, 0, tzinfo=timezone.utc)
    incident_id = ""
    for idx in range(1, 4):
        create_res = handlers["create_report"](
            {
                "body": json.dumps(
                    {
                        "locality_id": "WARD-172#GANDHI-NAGAR-3M",
                        "category": "turbidity",
                        "summary": f"Cloudy sediment report #{idx}",
                        "resident_token": f"citizen-{idx}",
                        "photo_s3_key": s3_key if idx == 1 else None,
                        "observed_at": (base_time + timedelta(minutes=idx * 4)).isoformat(),
                    }
                )
            }
        )
        assert create_res["statusCode"] == 201
        incident_id = json.loads(create_res["body"])["incident"]["id"]

    # Retrieve filtered incidents -> must show 1 advisory, suspected, no confidencePct
    list_inc_res = handlers["list_incidents"](
        {"queryStringParameters": {"severity": "advisory"}}
    )
    assert list_inc_res["statusCode"] == 200
    inc_body = json.loads(list_inc_res["body"])
    assert inc_body["count"] == 1
    inc = inc_body["items"][0]
    assert inc["verification_status"] == "suspected"
    assert inc["corroboration_count"] == 3
    assert "confidence_pct" not in inc
    assert len(inc["detection_reasons"]) >= 2

    # Steward verifies and resolves incident
    patch_res = handlers["update_status"](
        {
            "pathParameters": {"incident_id": incident_id},
            "body": json.dumps(
                {
                    "severity": "resolved",
                    "verification_status": "verified",
                    "reason": "Valve flushed and water cleared by ward crew.",
                    "actor_label": "Ward 172 Steward",
                }
            ),
        }
    )
    assert patch_res["statusCode"] == 200
    patch_body = json.loads(patch_res["body"])
    assert patch_body["incident"]["severity"] == "resolved"
    assert patch_body["incident"]["verification_status"] == "verified"
    assert patch_body["notification_dispatched"] is True

    detail_res = handlers["get_incident"](
        {"pathParameters": {"incident_id": incident_id}}
    )
    assert detail_res["statusCode"] == 200
    detail_body = json.loads(detail_res["body"])
    assert len(detail_body["history"]) == 3  # watch -> advisory -> resolved
    assert detail_body["history"][-1]["actor_type"] == "ward_steward"


def test_lambda_handler_error_status_codes() -> None:
    handlers = _build_lambda_handlers()

    bad_json = handlers["create_report"]({"body": "{broken"})
    assert bad_json["statusCode"] == 400

    validation_err = handlers["create_report"]({"body": json.dumps({"locality_id": "x"})})
    assert validation_err["statusCode"] == 422

    missing_inc = handlers["get_incident"](
        {"pathParameters": {"incident_id": "NN-DOES-NOT-EXIST"}}
    )
    assert missing_inc["statusCode"] == 404


def test_staff_status_updates_require_cognito_staff_group_when_claims_are_present() -> None:
    handlers = _build_lambda_handlers()
    create_res = handlers["create_report"](
        {
            "body": json.dumps(
                {
                    "locality_id": "WARD-172#GANDHI-NAGAR-3M",
                    "category": "turbidity",
                    "summary": "Cloudy sediment observed at the tap.",
                    "resident_token": "auth-test-resident",
                }
            )
        }
    )
    incident_id = json.loads(create_res["body"])["incident"]["id"]
    request = {
        "pathParameters": {"incident_id": incident_id},
        "requestContext": {
            "authorizer": {"claims": {"cognito:groups": "resident"}}
        },
        "body": json.dumps(
            {
                "severity": "resolved",
                "reason": "Rejected by resident-role guard for test.",
            }
        ),
    }

    denied = handlers["update_status"](request)
    assert denied["statusCode"] == 403

    request["requestContext"]["authorizer"]["claims"]["cognito:groups"] = "steward"
    allowed = handlers["update_status"](request)
    assert allowed["statusCode"] == 200
