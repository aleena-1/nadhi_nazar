"""In-memory repository, SNS publisher, and S3 presigner for local testing without AWS."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from ..domain.models import (
    IncidentCategory,
    IncidentHistoryEntry,
    Locality,
    OperationalSeverity,
    PatternFamily,
    WaterIncident,
    WaterReport,
    ensure_utc,
)


def default_localities() -> list[Locality]:
    """Return representative sample localities for local tests and hackathon demos."""
    return [
        Locality(
            locality_id="WARD-172#GANDHI-NAGAR-3M",
            ward_id="172",
            ward_name="Ward 172 · Adyar Basin",
            neighbourhood="Gandhi Nagar 3rd Main",
            coordinates_label="Zone South-B · Main Feeder 4",
            map_x=64.0,
            map_y=36.0,
        ),
        Locality(
            locality_id="WARD-88#HAL-2ND-12C",
            ward_id="88",
            ward_name="Ward 88 · Indiranagar East",
            neighbourhood="HAL 2nd Stage, 12th Cross",
            coordinates_label="Zone East-A · Sub-Line 11",
            map_x=33.0,
            map_y=52.0,
        ),
        Locality(
            locality_id="WARD-41#PAUD-ROAD-L6",
            ward_id="41",
            ward_name="Ward 41 · Kothrud North",
            neighbourhood="Paud Road Lane 6",
            coordinates_label="Zone West-C · Tanker Loop 2",
            map_x=48.0,
            map_y=71.0,
        ),
        Locality(
            locality_id="WARD-19#SALT-LAKE-CF",
            ward_id="19",
            ward_name="Ward 19 · Salt Lake Sector II",
            neighbourhood="Block CF & Park Perimeter",
            coordinates_label="Zone North-D · Ring Main 1",
            map_x=77.0,
            map_y=64.0,
        ),
        Locality(
            locality_id="WARD-64#MALLESWARAM-8C",
            ward_id="64",
            ward_name="Ward 64 · Malleswaram West",
            neighbourhood="8th Cross, Sampige Road",
            coordinates_label="Zone Central-A · Feeder 2",
            map_x=41.0,
            map_y=31.0,
        ),
    ]


class InMemoryLocalityRepository:
    def __init__(self, seed_defaults: bool = True) -> None:
        self._items: dict[str, Locality] = {}
        if seed_defaults:
            for loc in default_localities():
                self._items[loc.locality_id] = loc

    def get_by_id(self, locality_id: str) -> Locality | None:
        return self._items.get(locality_id)

    def list_active(self) -> list[Locality]:
        return sorted(
            [loc for loc in self._items.values() if loc.active],
            key=lambda loc: loc.locality_id,
        )

    def upsert(self, locality: Locality) -> None:
        self._items[locality.locality_id] = locality


class InMemoryReportRepository:
    def __init__(self) -> None:
        self._by_id: dict[str, WaterReport] = {}
        self._by_dedup: dict[str, str] = {}

    def save(self, report: WaterReport) -> None:
        self._by_id[report.report_id] = report
        self._by_dedup[report.dedup_key] = report.report_id

    def get_by_id(self, report_id: str) -> WaterReport | None:
        return self._by_id.get(report_id)

    def find_by_dedup_key(self, dedup_key: str) -> WaterReport | None:
        report_id = self._by_dedup.get(dedup_key)
        if not report_id:
            return None
        return self._by_id.get(report_id)

    def list_by_locality_since(
        self,
        locality_id: str,
        since: datetime,
        until: datetime | None = None,
        category: IncidentCategory | None = None,
        limit: int = 100,
    ) -> list[WaterReport]:
        since_utc = ensure_utc(since)
        until_utc = ensure_utc(until) if until else None
        matches: list[WaterReport] = []
        for report in self._by_id.values():
            if report.locality_id != locality_id:
                continue
            obs = ensure_utc(report.observed_at)
            if obs < since_utc:
                continue
            if until_utc is not None and obs > until_utc:
                continue
            if category is not None and report.category != category:
                continue
            matches.append(report)
        matches.sort(key=lambda r: ensure_utc(r.observed_at), reverse=True)
        return matches[:limit]

    def link_to_incident(self, report_ids: list[str], incident_id: str) -> None:
        for rid in report_ids:
            if rid in self._by_id:
                self._by_id[rid].incident_id = incident_id


class InMemoryIncidentRepository:
    def __init__(self) -> None:
        self._incidents: dict[str, WaterIncident] = {}
        self._history: dict[str, list[IncidentHistoryEntry]] = {}

    def save(self, incident: WaterIncident) -> None:
        self._incidents[incident.incident_id] = incident

    def get_by_id(self, incident_id: str) -> WaterIncident | None:
        return self._incidents.get(incident_id)

    def list_incidents(
        self,
        severity: OperationalSeverity | None = None,
        locality_id: str | None = None,
        limit: int = 50,
    ) -> list[WaterIncident]:
        items = list(self._incidents.values())
        if severity is not None:
            items = [item for item in items if item.severity == severity]
        if locality_id is not None:
            items = [item for item in items if item.locality_id == locality_id]
        items.sort(key=lambda item: ensure_utc(item.updated_at), reverse=True)
        return items[:limit]

    def find_open_by_locality_and_pattern(
        self,
        locality_id: str,
        pattern_family: PatternFamily,
        active_since: datetime,
    ) -> WaterIncident | None:
        cutoff = ensure_utc(active_since)
        candidates = [
            inc
            for inc in self._incidents.values()
            if inc.locality_id == locality_id
            and inc.pattern_family == pattern_family
            and inc.severity != OperationalSeverity.RESOLVED
            and ensure_utc(inc.last_report_at) >= cutoff
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda inc: ensure_utc(inc.last_report_at), reverse=True)
        return candidates[0]

    def append_history(self, entry: IncidentHistoryEntry) -> None:
        self._history.setdefault(entry.incident_id, []).append(entry)

    def list_history(self, incident_id: str) -> list[IncidentHistoryEntry]:
        entries = list(self._history.get(incident_id, []))
        entries.sort(key=lambda e: ensure_utc(e.changed_at))
        return entries


class InMemoryNotificationPublisher:
    def __init__(self) -> None:
        self.published_events: list[dict[str, object]] = []

    def publish_incident_event(
        self,
        incident: WaterIncident,
        event_kind: str,
        reasons: list[str],
    ) -> bool:
        self.published_events.append(
            {
                "incident_id": incident.incident_id,
                "locality_id": incident.locality_id,
                "severity": incident.severity.value,
                "verification_status": incident.verification_status.value,
                "event_kind": event_kind,
                "corroboration_count": incident.corroboration_count,
                "reasons": list(reasons),
            }
        )
        return True


class InMemoryEvidenceStorage:
    def __init__(self, bucket_name: str = "nadhinazar-demo-evidence", ttl_seconds: int = 300) -> None:
        self.bucket_name = bucket_name
        self.ttl_seconds = ttl_seconds
        self.uploads: dict[str, bytes] = {}

    def create_presigned_upload(
        self,
        locality_id: str,
        content_type: str,
        size_bytes: int,
    ) -> dict[str, str | int]:
        ext = content_type.split("/")[-1].replace("jpeg", "jpg")
        s3_key = f"evidence/{locality_id}/{uuid4().hex}.{ext}"
        return {
            "upload_url": f"http://127.0.0.1:8000/api/v1/evidence/upload?key={s3_key}",
            "s3_key": s3_key,
            "expires_in_seconds": self.ttl_seconds,
            "max_bytes": size_bytes,
        }

    def save_upload(self, s3_key: str, content: bytes) -> None:
        self.uploads[s3_key] = content
