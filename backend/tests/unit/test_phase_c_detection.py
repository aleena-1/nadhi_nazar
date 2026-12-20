"""Phase C unit tests for deterministic incident detection (same-category & related-category patterns)."""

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
from nadhinazar.schemas.report import CreateReportRequest
from nadhinazar.services.incident_detection_service import IncidentDetectionService
from nadhinazar.services.report_service import ReportService


def _wire_pipeline():
    config = AppConfig(
        resident_hash_salt="phase-c-salt",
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
    return report_svc, incidents, notifier


def test_same_category_escalation_stays_suspected_and_notifies_on_transitions() -> None:
    report_svc, incident_repo, notifier = _wire_pipeline()
    t0 = datetime(2026, 12, 18, 6, 0, 0, tzinfo=timezone.utc)

    # 1st & 2nd distinct residents -> Watch (no SNS alert yet)
    for idx in range(1, 3):
        res = report_svc.submit_report(
            CreateReportRequest(
                locality_id="WARD-172#GANDHI-NAGAR-3M",
                category=IncidentCategory.TURBIDITY,
                summary=f"Cloudy water observation #{idx}",
                resident_token=f"resident-{idx}",
                observed_at=t0 + timedelta(minutes=idx * 2),
            )
        )
        assert res.incident is not None
        assert res.incident.severity == OperationalSeverity.WATCH
        assert res.incident.verification_status == VerificationStatus.SUSPECTED
        assert res.notification_dispatched is False

    # 3rd resident -> Advisory (SNS notified once)
    r3 = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-172#GANDHI-NAGAR-3M",
            category=IncidentCategory.TURBIDITY,
            summary="Silt sediment in sump inlet.",
            resident_token="resident-3",
            observed_at=t0 + timedelta(minutes=8),
        )
    )
    assert r3.incident is not None
    assert r3.incident.severity == OperationalSeverity.ADVISORY
    assert r3.incident.verification_status == VerificationStatus.SUSPECTED
    assert r3.incident.corroboration_count == 3
    assert r3.incident.cluster_mode == "same_category"
    assert r3.notification_dispatched is True
    assert len(notifier.published_events) == 1

    # 4th resident -> still Advisory (must NOT re-spam SNS)
    r4 = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-172#GANDHI-NAGAR-3M",
            category=IncidentCategory.TURBIDITY,
            summary="Brownish tap flow.",
            resident_token="resident-4",
            observed_at=t0 + timedelta(minutes=12),
        )
    )
    assert r4.incident is not None
    assert r4.incident.severity == OperationalSeverity.ADVISORY
    assert r4.notification_dispatched is False
    assert len(notifier.published_events) == 1

    # 5th resident -> Alert (SNS notified on escalation, still suspected!)
    r5 = report_svc.submit_report(
        CreateReportRequest(
            locality_id="WARD-172#GANDHI-NAGAR-3M",
            category=IncidentCategory.TURBIDITY,
            summary="Heavy mud in morning supply.",
            resident_token="resident-5",
            observed_at=t0 + timedelta(minutes=16),
        )
    )
    assert r5.incident is not None
    assert r5.incident.severity == OperationalSeverity.ALERT
    assert r5.incident.verification_status == VerificationStatus.SUSPECTED
    assert r5.incident.corroboration_count == 5
    assert r5.notification_dispatched is True
    assert len(notifier.published_events) == 2

    history = incident_repo.list_history(r5.incident.incident_id)
    assert [h.new_severity for h in history] == [
        OperationalSeverity.WATCH,
        OperationalSeverity.ADVISORY,
        OperationalSeverity.ALERT,
    ]


def test_related_category_pattern_clusters_across_distribution_categories() -> None:
    report_svc, _, notifier = _wire_pipeline()
    t0 = datetime(2026, 12, 18, 7, 0, 0, tzinfo=timezone.utc)

    # Mix of pressure-drop, pipeline-leak, and supply-outage in same locality + 60m window
    categories = [
        IncidentCategory.PRESSURE_DROP,
        IncidentCategory.PIPELINE_LEAK,
        IncidentCategory.SUPPLY_OUTAGE,
    ]
    last_result = None
    for idx, cat in enumerate(categories, start=1):
        last_result = report_svc.submit_report(
            CreateReportRequest(
                locality_id="WARD-88#HAL-2ND-12C",
                category=cat,
                summary=f"Related issue observed: {cat.value}",
                resident_token=f"hal-resident-{idx}",
                observed_at=t0 + timedelta(minutes=idx * 5),
            )
        )

    assert last_result is not None and last_result.incident is not None
    inc = last_result.incident
    assert inc.cluster_mode == "related_category_pattern"
    assert inc.severity == OperationalSeverity.ADVISORY
    assert inc.verification_status == VerificationStatus.SUSPECTED
    assert inc.corroboration_count == 3
    assert len(inc.matched_categories) == 3
    assert any("related signals" in reason.lower() for reason in inc.detection_reasons)
    assert len(notifier.published_events) == 1
