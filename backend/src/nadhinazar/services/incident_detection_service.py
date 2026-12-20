"""Service coordinating deterministic incident detection, history, and SNS alerts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4

from ..config import AppConfig
from ..domain.detector import DetectionThresholds, evaluate_cluster, monotonic_severity
from ..domain.errors import LocalityNotFoundError
from ..domain.models import (
    CATEGORY_PATTERN_FAMILY,
    IncidentCategory,
    IncidentHistoryEntry,
    OperationalSeverity,
    VerificationStatus,
    WaterIncident,
    WaterReport,
    ensure_utc,
    utc_now,
)
from ..ports.repositories import (
    IncidentRepository,
    LocalityRepository,
    NotificationPublisher,
    ReportRepository,
)


@dataclass(frozen=True)
class DetectionResult:
    incident: WaterIncident
    transition: str
    notification_dispatched: bool
    evaluated_reports: int


class IncidentDetectionService:
    def __init__(
        self,
        config: AppConfig,
        locality_repo: LocalityRepository,
        report_repo: ReportRepository,
        incident_repo: IncidentRepository,
        notifier: NotificationPublisher | None = None,
    ) -> None:
        self._config = config
        self._localities = locality_repo
        self._reports = report_repo
        self._incidents = incident_repo
        self._notifier = notifier

    def get_incident(self, incident_id: str) -> WaterIncident | None:
        return self._incidents.get_by_id(incident_id)

    def evaluate_report(self, report: WaterReport) -> DetectionResult:
        return self.detect_for_locality(
            locality_id=report.locality_id,
            category=report.category,
            as_of=report.observed_at,
        )

    def detect_for_locality(
        self,
        locality_id: str,
        category: IncidentCategory,
        as_of: datetime | None = None,
    ) -> DetectionResult:
        locality = self._localities.get_by_id(locality_id)
        if locality is None:
            raise LocalityNotFoundError(f"Unknown locality '{locality_id}'.")

        reference_time = ensure_utc(as_of) if as_of else utc_now()
        window_minutes = self._config.detection_window_minutes
        since = reference_time - timedelta(minutes=window_minutes)

        reports_in_window = self._reports.list_by_locality_since(
            locality_id=locality_id,
            since=since,
            until=reference_time,
            limit=200,
        )

        # Exclude reports already closed under a resolved incident so new reports start fresh.
        incident_cache: dict[str, WaterIncident | None] = {}
        active_reports: list[WaterReport] = []
        for rep in reports_in_window:
            if rep.incident_id is None:
                active_reports.append(rep)
                continue
            if rep.incident_id not in incident_cache:
                incident_cache[rep.incident_id] = self._incidents.get_by_id(
                    rep.incident_id
                )
            linked = incident_cache[rep.incident_id]
            if linked is None or linked.severity != OperationalSeverity.RESOLVED:
                active_reports.append(rep)

        thresholds = DetectionThresholds(
            detection_window_minutes=window_minutes,
            advisory_min_corroborations=self._config.advisory_min_corroborations,
            alert_min_corroborations=self._config.alert_min_corroborations,
            related_pattern_advisory_min=self._config.related_pattern_advisory_min,
            related_pattern_alert_min=self._config.related_pattern_alert_min,
        )

        evaluation = evaluate_cluster(
            locality=locality,
            trigger_category=category,
            reports_in_window=active_reports,
            thresholds=thresholds,
        )

        pattern_family = CATEGORY_PATTERN_FAMILY[category]
        existing = self._incidents.find_open_by_locality_and_pattern(
            locality_id=locality_id,
            pattern_family=pattern_family,
            active_since=since,
        )

        now = utc_now()
        notification_dispatched = False

        if existing is None:
            incident_id = (
                f"NN-{reference_time.strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}"
            )
            incident = WaterIncident(
                incident_id=incident_id,
                locality_id=locality.locality_id,
                ward_name=locality.ward_name,
                neighbourhood=locality.neighbourhood,
                coordinates_label=locality.coordinates_label,
                map_x=locality.map_x,
                map_y=locality.map_y,
                primary_category=evaluation.primary_category,
                pattern_family=evaluation.pattern_family,
                matched_categories=evaluation.matched_categories,
                cluster_mode=evaluation.cluster_mode,
                severity=evaluation.severity,
                verification_status=VerificationStatus.SUSPECTED,
                summary=evaluation.representative_summary,
                corroboration_count=evaluation.corroboration_count,
                report_count=evaluation.report_count,
                detection_reasons=evaluation.detection_reasons,
                window_start=evaluation.window_start,
                last_report_at=evaluation.last_report_at,
                created_at=now,
                updated_at=now,
            )
            transition = f"created -> {incident.severity.value}"
            previous_severity: OperationalSeverity | None = None
            previous_verification: VerificationStatus | None = None
        else:
            previous_severity = existing.severity
            previous_verification = existing.verification_status
            next_severity = monotonic_severity(existing.severity, evaluation.severity)

            existing.primary_category = evaluation.primary_category
            existing.matched_categories = evaluation.matched_categories
            existing.cluster_mode = evaluation.cluster_mode
            existing.severity = next_severity
            # Auto-detection never promotes verification_status on its own.
            existing.summary = evaluation.representative_summary
            existing.corroboration_count = evaluation.corroboration_count
            existing.report_count = evaluation.report_count
            existing.detection_reasons = evaluation.detection_reasons
            existing.last_report_at = evaluation.last_report_at
            existing.updated_at = now

            incident = existing
            transition = (
                f"{previous_severity.value} -> {incident.severity.value}"
                if previous_severity != incident.severity
                else f"updated ({incident.severity.value})"
            )

        # Dispatch SNS only on escalation into advisory/alert when not already notified at that severity.
        should_notify = (
            incident.severity in (OperationalSeverity.ADVISORY, OperationalSeverity.ALERT)
            and incident.last_notified_severity != incident.severity
        )
        if should_notify and self._notifier is not None:
            notification_dispatched = self._notifier.publish_incident_event(
                incident=incident,
                event_kind="incident_escalated",
                reasons=incident.detection_reasons,
            )
            if notification_dispatched:
                incident.last_notified_severity = incident.severity

        self._incidents.save(incident)
        self._reports.link_to_incident(evaluation.report_ids, incident.incident_id)

        if previous_severity != incident.severity:
            self._incidents.append_history(
                IncidentHistoryEntry(
                    event_id=f"EVT-{uuid4().hex[:10].upper()}",
                    incident_id=incident.incident_id,
                    changed_at=now,
                    previous_severity=previous_severity,
                    new_severity=incident.severity,
                    previous_verification_status=previous_verification,
                    new_verification_status=incident.verification_status,
                    corroboration_count=incident.corroboration_count,
                    reasons=list(incident.detection_reasons),
                    actor_type="system_detector",
                    actor_label="Deterministic Detection Engine",
                )
            )

        return DetectionResult(
            incident=incident,
            transition=transition,
            notification_dispatched=notification_dispatched,
            evaluated_reports=len(active_reports),
        )
