"""Phase B unit tests for report validation, privacy hashing, evidence presign, and duplicate suppression."""

from datetime import datetime, timedelta, timezone

import pytest

from nadhinazar.adapters.memory_repo import (
    InMemoryEvidenceStorage,
    InMemoryLocalityRepository,
    InMemoryReportRepository,
)
from nadhinazar.config import AppConfig
from nadhinazar.domain.errors import InvalidInputError, LocalityNotFoundError
from nadhinazar.domain.models import IncidentCategory
from nadhinazar.schemas.evidence import PresignEvidenceRequest
from nadhinazar.schemas.report import CreateReportRequest, ReportResponse
from nadhinazar.services.evidence_service import EvidenceService
from nadhinazar.services.report_service import ReportService


def _build_services():
    config = AppConfig(resident_hash_salt="test-salt", dedup_window_minutes=15)
    localities = InMemoryLocalityRepository()
    reports = InMemoryReportRepository()
    evidence = InMemoryEvidenceStorage()
    return (
        config,
        ReportService(config=config, locality_repo=localities, report_repo=reports),
        EvidenceService(config=config, locality_repo=localities, evidence_storage=evidence),
        reports,
    )


def test_submit_valid_report_and_suppress_duplicate() -> None:
    _, report_svc, _, report_repo = _build_services()
    t0 = datetime(2026, 12, 18, 6, 5, 0, tzinfo=timezone.utc)

    req = CreateReportRequest(
        locality_id="WARD-172#GANDHI-NAGAR-3M",
        category=IncidentCategory.TURBIDITY,
        summary="Brownish silt coming out of tap during morning supply.",
        resident_token="household-session-101",
        observed_at=t0,
    )

    first = report_svc.submit_report(req)
    assert first.duplicate_suppressed is False
    assert first.report.resident_hash.startswith("res_")
    assert "household-session-101" not in first.report.resident_hash

    # Same resident, same locality & category within 15-minute bucket -> suppressed
    dup_req = CreateReportRequest(
        locality_id="WARD-172#GANDHI-NAGAR-3M",
        category=IncidentCategory.TURBIDITY,
        summary="Submitting again quickly!",
        resident_token="household-session-101",
        observed_at=t0 + timedelta(minutes=4),
    )
    second = report_svc.submit_report(dup_req)
    assert second.duplicate_suppressed is True
    assert second.report.report_id == first.report.report_id

    # Only 1 stored report in repository
    stored = report_repo.list_by_locality_since(
        "WARD-172#GANDHI-NAGAR-3M",
        since=t0 - timedelta(minutes=10),
        until=t0 + timedelta(minutes=30),
    )
    assert len(stored) == 1

    # Response schema omits resident_hash
    dto = ReportResponse.from_domain(first.report)
    assert "resident_hash" not in dto.model_dump()


def test_reject_unknown_locality_and_invalid_photo_prefix() -> None:
    _, report_svc, evidence_svc, _ = _build_services()

    with pytest.raises(LocalityNotFoundError):
        report_svc.submit_report(
            CreateReportRequest(
                locality_id="WARD-999#UNKNOWN",
                category=IncidentCategory.TURBIDITY,
                summary="Unknown locality test.",
                resident_token="user-1",
            )
        )

    with pytest.raises(InvalidInputError):
        report_svc.submit_report(
            CreateReportRequest(
                locality_id="WARD-172#GANDHI-NAGAR-3M",
                category=IncidentCategory.TURBIDITY,
                summary="Photo from another locality should fail.",
                resident_token="user-1",
                photo_s3_key="evidence/WARD-88#HAL-2ND-12C/fake.jpg",
            )
        )

    presigned = evidence_svc.create_presigned_upload(
        PresignEvidenceRequest(
            locality_id="WARD-172#GANDHI-NAGAR-3M",
            content_type="image/jpeg",
            size_bytes=200_000,
        )
    )
    assert presigned.s3_key.startswith("evidence/WARD-172#GANDHI-NAGAR-3M/")
