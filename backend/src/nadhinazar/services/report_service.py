"""Report submission, duplicate suppression, and retrieval service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4

from ..config import AppConfig
from ..domain.errors import InvalidInputError, LocalityNotFoundError
from ..domain.models import (
    IncidentCategory,
    WaterIncident,
    WaterReport,
    build_dedup_key,
    ensure_utc,
    hash_resident_identifier,
    utc_now,
)
from ..ports.repositories import LocalityRepository, ReportRepository
from ..schemas.report import CreateReportRequest


@dataclass(frozen=True)
class SubmitReportResult:
    report: WaterReport
    duplicate_suppressed: bool
    incident: WaterIncident | None = None
    notification_dispatched: bool = False


class ReportService:
    def __init__(
        self,
        config: AppConfig,
        locality_repo: LocalityRepository,
        report_repo: ReportRepository,
        incident_detector: object | None = None,
    ) -> None:
        self._config = config
        self._localities = locality_repo
        self._reports = report_repo
        self._detector = incident_detector

    def submit_report(self, request: CreateReportRequest) -> SubmitReportResult:
        locality = self._localities.get_by_id(request.locality_id)
        if locality is None or not locality.active:
            raise LocalityNotFoundError(
                f"Locality '{request.locality_id}' is not registered or active."
            )

        if request.photo_s3_key is not None:
            expected_prefix = f"evidence/{request.locality_id}/"
            if not request.photo_s3_key.startswith(expected_prefix):
                raise InvalidInputError(
                    f"photo_s3_key must belong to '{expected_prefix}'."
                )

        now = utc_now()
        observed_at = ensure_utc(request.observed_at) if request.observed_at else now
        if observed_at > now + timedelta(minutes=5):
            raise InvalidInputError("observed_at cannot be far in the future.")

        resident_hash = hash_resident_identifier(
            request.resident_token, self._config.resident_hash_salt
        )
        dedup_key = build_dedup_key(
            locality_id=request.locality_id,
            category=request.category,
            resident_hash=resident_hash,
            observed_at=observed_at,
            dedup_window_minutes=self._config.dedup_window_minutes,
        )

        existing = self._reports.find_by_dedup_key(dedup_key)
        if existing is not None:
            existing_incident = None
            if (
                self._detector is not None
                and existing.incident_id is not None
                and hasattr(self._detector, "get_incident")
            ):
                existing_incident = self._detector.get_incident(existing.incident_id)
            return SubmitReportResult(
                report=existing,
                duplicate_suppressed=True,
                incident=existing_incident,
                notification_dispatched=False,
            )

        report = WaterReport(
            report_id=f"REP-{uuid4().hex[:12].upper()}",
            locality_id=request.locality_id,
            category=request.category,
            summary=request.summary,
            resident_hash=resident_hash,
            dedup_key=dedup_key,
            observed_at=observed_at,
            created_at=now,
            photo_s3_key=request.photo_s3_key,
        )
        self._reports.save(report)

        incident: WaterIncident | None = None
        notification_dispatched = False
        if self._detector is not None and hasattr(self._detector, "evaluate_report"):
            detection = self._detector.evaluate_report(report)
            incident = detection.incident
            notification_dispatched = detection.notification_dispatched
            report.incident_id = incident.incident_id

        return SubmitReportResult(
            report=report,
            duplicate_suppressed=False,
            incident=incident,
            notification_dispatched=notification_dispatched,
        )

    def list_reports(
        self,
        locality_id: str,
        category: IncidentCategory | None = None,
        since_minutes: int = 120,
        limit: int = 25,
        as_of: datetime | None = None,
    ) -> list[WaterReport]:
        locality = self._localities.get_by_id(locality_id)
        if locality is None:
            raise LocalityNotFoundError(f"Locality '{locality_id}' not found.")

        reference = ensure_utc(as_of) if as_of else utc_now()
        since = reference - timedelta(minutes=max(1, since_minutes))
        return self._reports.list_by_locality_since(
            locality_id=locality_id,
            since=since,
            until=reference,
            category=category,
            limit=max(1, min(limit, 100)),
        )
