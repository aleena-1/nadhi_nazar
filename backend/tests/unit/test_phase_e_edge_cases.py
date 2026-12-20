"""Phase E comprehensive unit tests for clustering edges, duplicates, escalation, and resolution."""

from datetime import datetime, timedelta, timezone

from nadhinazar.adapters.memory_repo import (
    InMemoryIncidentRepository,
    InMemoryLocalityRepository,
    InMemoryNotificationPublisher,
    InMemoryReportRepository,
)
from nadhinazar.config import AppConfig
from nadhinazar.domain.models import (
    IncidentCategory,
    OperationalSeverity,
    VerificationStatus,
)
from nadhinazar.schemas.incident import UpdateIncidentStatusRequest
from nadhinazar.schemas.report import CreateReportRequest
from nadhinazar.services.incident_detection_service import IncidentDetectionService
from nadhinazar.services.incident_service import IncidentService
from nadhinazar.services.report_service import ReportService


def _build_stack():
    config = AppConfig(
        resident_hash_salt="phase-e-salt",
        detection_window_minutes=60,
        dedup_window_minutes=15,
        advisory_min_corroborations=3,
        alert_min_corroborations=5,
        related_pattern_advisory_min=3,
        related_pattern_alert_min=5,
    )
    localities = InMemoryLocalityRepository()
    reports = InMemoryReportRepository()
    incidents = InMemoryIncidentRepository()
    notifier = InMemoryNotificationPublisher()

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
    return report_svc, detector, incident_svc, notifier


def test_duplicate_reports_from_single_resident_never_inflate_severity() -> None:
    report_svc, _, _, notifier = _build_stack()
    t0 = datetime(2026, 12, 18, 9, 0, 0, tzinfo=timezone.utc)

    first = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-41#PAUD-ROAD-L6",
            category=IncidentCategory.CONTAMINATION_ODOR,
            summary="Strong chemical odor from tap.",
            resident_token="same-device-token",
            observed_at=t0,
        )
    )
    assert first.incident is not None

    for minute in (2, 5, 9, 12):
        dup = report_svc.submit_report(
            CreateReportRequest(
                locality_id="WARD-41#PAUD-ROAD-L6",
                category=IncidentCategory.CONTAMINATION_ODOR,
                summary="Repeating report from same household.",
                resident_token="same-device-token",
                observed_at=t0 + timedelta(minutes=minute),
            )
        )
        assert dup.duplicate_suppressed is True
        assert dup.incident is not None
        assert dup.incident.corroboration_count == 1
        assert dup.incident.severity == OperationalSeverity.WATCH
        assert dup.incident.verification_status == VerificationStatus.SUSPECTED

    assert len(notifier.published_events) == 0


def test_single_resident_reporting_two_related_categories_counts_as_one_corroboration() -> None:
    report_svc, _, _, _ = _build_stack()
    t0 = datetime(2026, 12, 18, 10, 0, 0, tzinfo=timezone.utc)

    report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-172#GANDHI-NAGAR-3M",
            category=IncidentCategory.TURBIDITY,
            summary="Cloudy water.",
            resident_token="single-resident",
            observed_at=t0,
        )
    )
    second = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-172#GANDHI-NAGAR-3M",
            category=IncidentCategory.CONTAMINATION_ODOR,
            summary="Also smells chlorinated.",
            resident_token="single-resident",
            observed_at=t0 + timedelta(minutes=3),
        )
    )

    assert second.duplicate_suppressed is False
    assert second.incident is not None
    assert second.incident.cluster_mode == "related_category_pattern"
    assert second.incident.report_count == 2
    assert second.incident.corroboration_count == 1
    assert second.incident.severity == OperationalSeverity.WATCH


def test_reports_outside_time_window_do_not_cluster_together() -> None:
    report_svc, _, _, _ = _build_stack()
    t0 = datetime(2026, 12, 18, 5, 0, 0, tzinfo=timezone.utc)

    # Two reports at 05:00
    for idx in (1, 2):
        report_svc.submit_report(
            CreateReportRequest(
                locality_id="WARD-19#SALT-LAKE-CF",
                category=IncidentCategory.PRESSURE_DROP,
                summary=f"Morning trickle #{idx}",
                resident_token=f"early-{idx}",
                observed_at=t0 + timedelta(minutes=idx),
            )
        )

    # Next report 90 minutes later (outside 60m window) starts a fresh Watch incident
    later = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-19#SALT-LAKE-CF",
            category=IncidentCategory.PRESSURE_DROP,
            summary="Later pressure drop.",
            resident_token="late-3",
            observed_at=t0 + timedelta(minutes=90),
        )
    )

    assert later.incident is not None
    assert later.incident.corroboration_count == 1
    assert later.incident.severity == OperationalSeverity.WATCH


def test_resolved_incident_stays_closed_and_new_reports_open_new_incident() -> None:
    report_svc, _, incident_svc, notifier = _build_stack()
    t0 = datetime(2026, 12, 18, 11, 0, 0, tzinfo=timezone.utc)

    inc_id = ""
    for idx in range(1, 4):
        res = report_svc.submit_report(
            CreateReportRequest(
                locality_id="WARD-64#MALLESWARAM-8C",
                category=IncidentCategory.PIPELINE_LEAK,
                summary=f"Pipe leak #{idx}",
                resident_token=f"malleswaram-{idx}",
                observed_at=t0 + timedelta(minutes=idx * 3),
            )
        )
        assert res.incident is not None
        inc_id = res.incident.incident_id

    resolved_inc, _, notified = incident_svc.update_status(
        inc_id,
        UpdateIncidentStatusRequest(
            severity=OperationalSeverity.RESOLVED,
            verification_status=VerificationStatus.VERIFIED,
            reason="Leak clamped by maintenance team.",
            actor_label="Ward 64 Steward",
        ),
    )
    assert resolved_inc.severity == OperationalSeverity.RESOLVED
    assert resolved_inc.verification_status == VerificationStatus.VERIFIED
    assert notified is True

    # New report 20m later opens a brand-new suspected Watch incident
    follow_up = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-64#MALLESWARAM-8C",
            category=IncidentCategory.PIPELINE_LEAK,
            summary="Fresh seepage near junction.",
            resident_token="malleswaram-99",
            observed_at=t0 + timedelta(minutes=25),
        )
    )
    assert follow_up.incident is not None
    assert follow_up.incident.incident_id != inc_id
    assert follow_up.incident.severity == OperationalSeverity.WATCH
    assert follow_up.incident.verification_status == VerificationStatus.SUSPECTED
    assert len(notifier.published_events) == 2  # initial advisory + resolved


def test_dismissing_incident_resolves_it_with_audit_history() -> None:
    report_svc, _, incident_svc, _ = _build_stack()
    t0 = datetime(2026, 12, 18, 12, 0, 0, tzinfo=timezone.utc)

    res = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-41#PAUD-ROAD-L6",
            category=IncidentCategory.SUPPLY_OUTAGE,
            summary="Single building valve was shut internally.",
            resident_token="paud-1",
            observed_at=t0,
        )
    )
    assert res.incident is not None

    dismissed, entry, _ = incident_svc.update_status(
        res.incident.incident_id,
        UpdateIncidentStatusRequest(
            verification_status=VerificationStatus.DISMISSED,
            reason="Confirmed internal apartment sump valve shutoff, not feeder line.",
            actor_label="Ward 41 Volunteer",
        ),
    )
    assert dismissed.verification_status == VerificationStatus.DISMISSED
    assert dismissed.severity == OperationalSeverity.RESOLVED
    assert entry.new_verification_status == VerificationStatus.DISMISSED
