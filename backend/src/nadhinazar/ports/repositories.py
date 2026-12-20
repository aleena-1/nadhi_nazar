"""Repository and external service port interfaces (Protocol contracts)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from ..domain.models import (
    IncidentCategory,
    IncidentHistoryEntry,
    Locality,
    OperationalSeverity,
    PatternFamily,
    WaterIncident,
    WaterReport,
)


class LocalityRepository(Protocol):
    def get_by_id(self, locality_id: str) -> Locality | None: ...
    def list_active(self) -> list[Locality]: ...
    def upsert(self, locality: Locality) -> None: ...


class ReportRepository(Protocol):
    def save(self, report: WaterReport) -> None: ...
    def get_by_id(self, report_id: str) -> WaterReport | None: ...
    def find_by_dedup_key(self, dedup_key: str) -> WaterReport | None: ...
    def list_by_locality_since(
        self,
        locality_id: str,
        since: datetime,
        until: datetime | None = None,
        category: IncidentCategory | None = None,
        limit: int = 100,
    ) -> list[WaterReport]: ...
    def link_to_incident(self, report_ids: list[str], incident_id: str) -> None: ...


class IncidentRepository(Protocol):
    def save(self, incident: WaterIncident) -> None: ...
    def get_by_id(self, incident_id: str) -> WaterIncident | None: ...
    def list_incidents(
        self,
        severity: OperationalSeverity | None = None,
        locality_id: str | None = None,
        limit: int = 50,
    ) -> list[WaterIncident]: ...
    def find_open_by_locality_and_pattern(
        self,
        locality_id: str,
        pattern_family: PatternFamily,
        active_since: datetime,
    ) -> WaterIncident | None: ...
    def append_history(self, entry: IncidentHistoryEntry) -> None: ...
    def list_history(self, incident_id: str) -> list[IncidentHistoryEntry]: ...


class NotificationPublisher(Protocol):
    def publish_incident_event(
        self,
        incident: WaterIncident,
        event_kind: str,
        reasons: list[str],
    ) -> bool: ...


class EvidenceStorage(Protocol):
    def create_presigned_upload(
        self,
        locality_id: str,
        content_type: str,
        size_bytes: int,
    ) -> dict[str, str | int]: ...
