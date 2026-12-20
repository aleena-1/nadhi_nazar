"""Incident retrieval and steward status/verification management service."""

from __future__ import annotations

from uuid import uuid4

from ..domain.errors import IncidentNotFoundError, InvalidInputError
from ..domain.models import (
    IncidentHistoryEntry,
    Locality,
    OperationalSeverity,
    VerificationStatus,
    WaterIncident,
    utc_now,
)
from ..ports.repositories import (
    IncidentRepository,
    LocalityRepository,
    NotificationPublisher,
)
from ..schemas.incident import UpdateIncidentStatusRequest


class IncidentService:
    def __init__(
        self,
        locality_repo: LocalityRepository,
        incident_repo: IncidentRepository,
        notifier: NotificationPublisher | None = None,
    ) -> None:
        self._localities = locality_repo
        self._incidents = incident_repo
        self._notifier = notifier

    def list_localities(self) -> list[Locality]:
        return self._localities.list_active()

    def list_incidents(
        self,
        severity: OperationalSeverity | None = None,
        locality_id: str | None = None,
        limit: int = 50,
    ) -> list[WaterIncident]:
        bounded_limit = max(1, min(limit, 100))
        return self._incidents.list_incidents(
            severity=severity,
            locality_id=locality_id,
            limit=bounded_limit,
        )

    def get_incident_detail(
        self, incident_id: str
    ) -> tuple[WaterIncident, list[IncidentHistoryEntry]]:
        incident = self._incidents.get_by_id(incident_id)
        if incident is None:
            raise IncidentNotFoundError(f"Incident '{incident_id}' not found.")
        history = self._incidents.list_history(incident_id)
        return incident, history

    def update_status(
        self,
        incident_id: str,
        request: UpdateIncidentStatusRequest,
    ) -> tuple[WaterIncident, IncidentHistoryEntry, bool]:
        if request.severity is None and request.verification_status is None:
            raise InvalidInputError(
                "At least one of 'severity' or 'verification_status' must be provided."
            )

        incident = self._incidents.get_by_id(incident_id)
        if incident is None:
            raise IncidentNotFoundError(f"Incident '{incident_id}' not found.")

        previous_severity = incident.severity
        previous_verification = incident.verification_status

        next_severity = request.severity or incident.severity
        next_verification = request.verification_status or incident.verification_status

        # Dismissed incidents cannot simultaneously remain active Alerts without verification review.
        if (
            next_verification == VerificationStatus.DISMISSED
            and next_severity != OperationalSeverity.RESOLVED
            and request.severity is None
        ):
            next_severity = OperationalSeverity.RESOLVED

        now = utc_now()
        incident.severity = next_severity
        incident.verification_status = next_verification
        incident.status_note = request.reason
        incident.updated_at = now

        reasons = [request.reason]
        history_entry = IncidentHistoryEntry(
            event_id=f"EVT-{uuid4().hex[:10].upper()}",
            incident_id=incident.incident_id,
            changed_at=now,
            previous_severity=previous_severity,
            new_severity=next_severity,
            previous_verification_status=previous_verification,
            new_verification_status=next_verification,
            corroboration_count=incident.corroboration_count,
            reasons=reasons,
            actor_type="ward_steward",
            actor_label=request.actor_label,
        )

        self._incidents.save(incident)
        self._incidents.append_history(history_entry)

        notified = False
        should_notify = (
            next_severity == OperationalSeverity.RESOLVED
            and previous_severity != OperationalSeverity.RESOLVED
        ) or (
            next_verification == VerificationStatus.VERIFIED
            and previous_verification != VerificationStatus.VERIFIED
            and next_severity in (OperationalSeverity.ADVISORY, OperationalSeverity.ALERT)
        )
        if should_notify and self._notifier is not None:
            event_kind = (
                "incident_resolved"
                if next_severity == OperationalSeverity.RESOLVED
                else "incident_verified"
            )
            notified = self._notifier.publish_incident_event(
                incident=incident,
                event_kind=event_kind,
                reasons=reasons,
            )

        return incident, history_entry, notified
