"""Phase F unit tests for AWS entrypoints (memory mode) and AWS boto3 adapters (stubbed offline)."""

import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock

from nadhinazar.adapters.dynamodb_repo import (
    DynamoDBIncidentRepository,
    DynamoDBLocalityRepository,
    DynamoDBReportRepository,
)
from nadhinazar.adapters.s3_evidence import S3EvidenceStorage
from nadhinazar.adapters.sns_notifier import SnsNotificationPublisher
from nadhinazar.domain.models import (
    IncidentCategory,
    Locality,
    OperationalSeverity,
    PatternFamily,
    VerificationStatus,
    WaterIncident,
    WaterReport,
)
from nadhinazar.handlers import aws_entrypoints


def test_aws_entrypoints_work_with_memory_backend(monkeypatch) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "memory")
    monkeypatch.setenv("ENVIRONMENT_NAME", "test")
    aws_entrypoints._build_container.cache_clear()

    health_res = aws_entrypoints.health({})
    assert health_res["statusCode"] == 200
    assert json.loads(health_res["body"])["environment"] == "test"

    loc_res = aws_entrypoints.list_localities({})
    assert loc_res["statusCode"] == 200
    assert json.loads(loc_res["body"])["count"] >= 4

    report_res = aws_entrypoints.create_report(
        {
            "body": json.dumps(
                {
                    "locality_id": "WARD-172#GANDHI-NAGAR-3M",
                    "category": "turbidity",
                    "summary": "Cloudy sample via entrypoint",
                    "resident_token": "entrypoint-user-1",
                }
            )
        }
    )
    assert report_res["statusCode"] == 201
    inc_id = json.loads(report_res["body"])["incident"]["id"]

    inc_detail = aws_entrypoints.get_incident_detail(
        {"pathParameters": {"incident_id": inc_id}}
    )
    assert inc_detail["statusCode"] == 200
    aws_entrypoints._build_container.cache_clear()


def test_dynamodb_adapters_serialize_and_deserialize_without_aws() -> None:
    fake_table = MagicMock()
    fake_resource = MagicMock()
    fake_resource.Table.return_value = fake_table

    loc_repo = DynamoDBLocalityRepository("localities", dynamodb_resource=fake_resource)
    loc = Locality(
        locality_id="WARD-1#TEST",
        ward_id="1",
        ward_name="Ward 1",
        neighbourhood="Test St",
        coordinates_label="Zone A",
        map_x=12.5,
        map_y=45.25,
    )
    loc_repo.upsert(loc)
    saved_loc = fake_table.put_item.call_args.kwargs["Item"]
    assert isinstance(saved_loc["map_x"], Decimal)
    fake_table.get_item.return_value = {"Item": saved_loc}
    loaded_loc = loc_repo.get_by_id("WARD-1#TEST")
    assert loaded_loc == loc

    now = datetime(2026, 12, 18, 12, 0, 0, tzinfo=timezone.utc)
    rep_repo = DynamoDBReportRepository("reports", dynamodb_resource=fake_resource)
    report = WaterReport(
        report_id="REP-123",
        locality_id="WARD-1#TEST",
        category=IncidentCategory.TURBIDITY,
        summary="Cloudy water",
        resident_hash="res_abc",
        dedup_key="WARD-1#TEST#turbidity#res_abc#b1",
        observed_at=now,
        created_at=now,
    )
    rep_repo.save(report)
    saved_rep = fake_table.put_item.call_args.kwargs["Item"]
    fake_table.query.return_value = {"Items": [saved_rep]}
    assert rep_repo.find_by_dedup_key(report.dedup_key) == report

    inc_repo = DynamoDBIncidentRepository(
        "incidents", "history", dynamodb_resource=fake_resource
    )
    incident = WaterIncident(
        incident_id="NN-1",
        locality_id="WARD-1#TEST",
        ward_name="Ward 1",
        neighbourhood="Test St",
        coordinates_label="Zone A",
        map_x=12.5,
        map_y=45.25,
        primary_category=IncidentCategory.TURBIDITY,
        pattern_family=PatternFamily.WATER_QUALITY,
        matched_categories=[IncidentCategory.TURBIDITY],
        cluster_mode="same_category",
        severity=OperationalSeverity.WATCH,
        verification_status=VerificationStatus.SUSPECTED,
        summary="Cloudy water",
        corroboration_count=1,
        report_count=1,
        detection_reasons=["1 distinct resident reported Silt & Turbidity Spike."],
        window_start=now,
        last_report_at=now,
        created_at=now,
        updated_at=now,
    )
    inc_repo.save(incident)
    saved_inc = fake_table.put_item.call_args.kwargs["Item"]
    fake_table.get_item.return_value = {"Item": saved_inc}
    loaded_inc = inc_repo.get_by_id("NN-1")
    assert loaded_inc == incident


def test_sns_and_s3_adapters_use_injected_clients() -> None:
    fake_sns = MagicMock()
    sns_pub = SnsNotificationPublisher(
        topic_arn="arn:aws:sns:ap-south-1:123456789012:nadhinazar-alerts",
        sns_client=fake_sns,
    )
    now = datetime(2026, 12, 18, 12, 0, 0, tzinfo=timezone.utc)
    incident = WaterIncident(
        incident_id="NN-2",
        locality_id="WARD-1#TEST",
        ward_name="Ward 1",
        neighbourhood="Test St",
        coordinates_label="Zone A",
        map_x=12.5,
        map_y=45.25,
        primary_category=IncidentCategory.TURBIDITY,
        pattern_family=PatternFamily.WATER_QUALITY,
        matched_categories=[IncidentCategory.TURBIDITY],
        cluster_mode="same_category",
        severity=OperationalSeverity.ADVISORY,
        verification_status=VerificationStatus.SUSPECTED,
        summary="Cloudy water",
        corroboration_count=3,
        report_count=3,
        detection_reasons=["3 residents reported turbidity."],
        window_start=now,
        last_report_at=now,
        created_at=now,
        updated_at=now,
    )
    assert sns_pub.publish_incident_event(incident, "incident_escalated", incident.detection_reasons) is True
    assert fake_sns.publish.called

    fake_s3 = MagicMock()
    fake_s3.generate_presigned_url.return_value = "https://bucket.s3.amazonaws.com/presigned"
    s3_store = S3EvidenceStorage("my-bucket", ttl_seconds=300, s3_client=fake_s3)
    res = s3_store.create_presigned_upload("WARD-1#TEST", "image/jpeg", 1024)
    assert res["upload_url"] == "https://bucket.s3.amazonaws.com/presigned"
    assert str(res["s3_key"]).startswith("evidence/WARD-1#TEST/")
    assert os.path.exists("backend/template.yaml")
