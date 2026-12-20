"""Amazon DynamoDB repository implementations using boto3."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key

from ..domain.models import (
    IncidentCategory,
    IncidentHistoryEntry,
    Locality,
    OperationalSeverity,
    PatternFamily,
    VerificationStatus,
    WaterIncident,
    WaterReport,
    ensure_utc,
)


def _iso(dt: datetime) -> str:
    return ensure_utc(dt).isoformat()


def _parse_dt(value: str) -> datetime:
    return ensure_utc(datetime.fromisoformat(value))


def _report_sk(observed_at: datetime, report_id: str) -> str:
    return f"{_iso(observed_at)}#{report_id}"


def _history_sk(changed_at: datetime, event_id: str) -> str:
    return f"{_iso(changed_at)}#{event_id}"


class DynamoDBLocalityRepository:
    def __init__(self, table_name: str, dynamodb_resource: Any | None = None) -> None:
        resource = dynamodb_resource or boto3.resource("dynamodb")
        self._table = resource.Table(table_name)

    def get_by_id(self, locality_id: str) -> Locality | None:
        res = self._table.get_item(Key={"locality_id": locality_id})
        item = res.get("Item")
        return self._to_domain(item) if item else None

    def list_active(self) -> list[Locality]:
        res = self._table.scan()
        items = [self._to_domain(row) for row in res.get("Items", [])]
        active = [loc for loc in items if loc.active]
        active.sort(key=lambda loc: loc.locality_id)
        return active

    def upsert(self, locality: Locality) -> None:
        self._table.put_item(
            Item={
                "locality_id": locality.locality_id,
                "ward_id": locality.ward_id,
                "ward_name": locality.ward_name,
                "neighbourhood": locality.neighbourhood,
                "coordinates_label": locality.coordinates_label,
                "map_x": Decimal(str(locality.map_x)),
                "map_y": Decimal(str(locality.map_y)),
                "active": locality.active,
            }
        )

    @staticmethod
    def _to_domain(item: dict[str, Any]) -> Locality:
        return Locality(
            locality_id=str(item["locality_id"]),
            ward_id=str(item["ward_id"]),
            ward_name=str(item["ward_name"]),
            neighbourhood=str(item["neighbourhood"]),
            coordinates_label=str(item["coordinates_label"]),
            map_x=float(item["map_x"]),
            map_y=float(item["map_y"]),
            active=bool(item.get("active", True)),
        )


class DynamoDBReportRepository:
    def __init__(self, table_name: str, dynamodb_resource: Any | None = None) -> None:
        resource = dynamodb_resource or boto3.resource("dynamodb")
        self._table = resource.Table(table_name)

    def save(self, report: WaterReport) -> None:
        item: dict[str, Any] = {
            "locality_id": report.locality_id,
            "observed_report_sk": _report_sk(report.observed_at, report.report_id),
            "report_id": report.report_id,
            "category": report.category.value,
            "summary": report.summary,
            "resident_hash": report.resident_hash,
            "dedup_key": report.dedup_key,
            "observed_at": _iso(report.observed_at),
            "created_at": _iso(report.created_at),
        }
        if report.photo_s3_key is not None:
            item["photo_s3_key"] = report.photo_s3_key
        if report.incident_id is not None:
            item["incident_id"] = report.incident_id
        self._table.put_item(Item=item)

    def get_by_id(self, report_id: str) -> WaterReport | None:
        res = self._table.query(
            IndexName="ReportByIdIndex",
            KeyConditionExpression=Key("report_id").eq(report_id),
            Limit=1,
        )
        items = res.get("Items", [])
        return self._to_domain(items[0]) if items else None

    def find_by_dedup_key(self, dedup_key: str) -> WaterReport | None:
        res = self._table.query(
            IndexName="ReportByDedupKeyIndex",
            KeyConditionExpression=Key("dedup_key").eq(dedup_key),
            Limit=1,
        )
        items = res.get("Items", [])
        return self._to_domain(items[0]) if items else None

    def list_by_locality_since(
        self,
        locality_id: str,
        since: datetime,
        until: datetime | None = None,
        category: IncidentCategory | None = None,
        limit: int = 100,
    ) -> list[WaterReport]:
        since_iso = _iso(since)
        if until is not None:
            until_iso = f"{_iso(until)}#~"
            key_cond = Key("locality_id").eq(locality_id) & Key(
                "observed_report_sk"
            ).between(since_iso, until_iso)
        else:
            key_cond = Key("locality_id").eq(locality_id) & Key(
                "observed_report_sk"
            ).gte(since_iso)

        res = self._table.query(
            KeyConditionExpression=key_cond,
            ScanIndexForward=False,
            Limit=limit,
        )
        reports = [self._to_domain(item) for item in res.get("Items", [])]
        if category is not None:
            reports = [r for r in reports if r.category == category]
        return reports

    def link_to_incident(self, report_ids: list[str], incident_id: str) -> None:
        for rid in report_ids:
            existing = self.get_by_id(rid)
            if existing is None or existing.incident_id == incident_id:
                continue
            self._table.update_item(
                Key={
                    "locality_id": existing.locality_id,
                    "observed_report_sk": _report_sk(
                        existing.observed_at, existing.report_id
                    ),
                },
                UpdateExpression="SET incident_id = :inc",
                ExpressionAttributeValues={":inc": incident_id},
            )

    @staticmethod
    def _to_domain(item: dict[str, Any]) -> WaterReport:
        return WaterReport(
            report_id=str(item["report_id"]),
            locality_id=str(item["locality_id"]),
            category=IncidentCategory(item["category"]),
            summary=str(item["summary"]),
            resident_hash=str(item["resident_hash"]),
            dedup_key=str(item["dedup_key"]),
            observed_at=_parse_dt(str(item["observed_at"])),
            created_at=_parse_dt(str(item["created_at"])),
            photo_s3_key=item.get("photo_s3_key"),
            incident_id=item.get("incident_id"),
        )


class DynamoDBIncidentRepository:
    def __init__(
        self,
        incidents_table: str,
        history_table: str,
        dynamodb_resource: Any | None = None,
    ) -> None:
        resource = dynamodb_resource or boto3.resource("dynamodb")
        self._incidents = resource.Table(incidents_table)
        self._history = resource.Table(history_table)

    def save(self, incident: WaterIncident) -> None:
        item: dict[str, Any] = {
            "incident_id": incident.incident_id,
            "locality_id": incident.locality_id,
            "locality_pattern_key": (
                f"{incident.locality_id}#{incident.pattern_family.value}"
            ),
            "ward_name": incident.ward_name,
            "neighbourhood": incident.neighbourhood,
            "coordinates_label": incident.coordinates_label,
            "map_x": Decimal(str(incident.map_x)),
            "map_y": Decimal(str(incident.map_y)),
            "primary_category": incident.primary_category.value,
            "pattern_family": incident.pattern_family.value,
            "matched_categories": [c.value for c in incident.matched_categories],
            "cluster_mode": incident.cluster_mode,
            "severity": incident.severity.value,
            "verification_status": incident.verification_status.value,
            "summary": incident.summary,
            "corroboration_count": incident.corroboration_count,
            "report_count": incident.report_count,
            "detection_reasons": list(incident.detection_reasons),
            "window_start": _iso(incident.window_start),
            "last_report_at": _iso(incident.last_report_at),
            "created_at": _iso(incident.created_at),
            "updated_at": _iso(incident.updated_at),
        }
        if incident.last_notified_severity is not None:
            item["last_notified_severity"] = incident.last_notified_severity.value
        if incident.status_note is not None:
            item["status_note"] = incident.status_note
        self._incidents.put_item(Item=item)

    def get_by_id(self, incident_id: str) -> WaterIncident | None:
        res = self._incidents.get_item(Key={"incident_id": incident_id})
        item = res.get("Item")
        return self._to_incident(item) if item else None

    def list_incidents(
        self,
        severity: OperationalSeverity | None = None,
        locality_id: str | None = None,
        limit: int = 50,
    ) -> list[WaterIncident]:
        if severity is not None:
            res = self._incidents.query(
                IndexName="BySeverityUpdatedIndex",
                KeyConditionExpression=Key("severity").eq(severity.value),
                ScanIndexForward=False,
                Limit=limit,
            )
            items = [self._to_incident(row) for row in res.get("Items", [])]
        else:
            res = self._incidents.scan(Limit=limit)
            items = [self._to_incident(row) for row in res.get("Items", [])]
            items.sort(key=lambda inc: ensure_utc(inc.updated_at), reverse=True)

        if locality_id is not None:
            items = [inc for inc in items if inc.locality_id == locality_id]
        return items[:limit]

    def find_open_by_locality_and_pattern(
        self,
        locality_id: str,
        pattern_family: PatternFamily,
        active_since: datetime,
    ) -> WaterIncident | None:
        pk = f"{locality_id}#{pattern_family.value}"
        res = self._incidents.query(
            IndexName="ByLocalityPatternWindowIndex",
            KeyConditionExpression=Key("locality_pattern_key").eq(pk)
            & Key("last_report_at").gte(_iso(active_since)),
            ScanIndexForward=False,
        )
        for row in res.get("Items", []):
            inc = self._to_incident(row)
            if inc.severity != OperationalSeverity.RESOLVED:
                return inc
        return None

    def append_history(self, entry: IncidentHistoryEntry) -> None:
        item: dict[str, Any] = {
            "incident_id": entry.incident_id,
            "changed_event_sk": _history_sk(entry.changed_at, entry.event_id),
            "event_id": entry.event_id,
            "changed_at": _iso(entry.changed_at),
            "new_severity": entry.new_severity.value,
            "new_verification_status": entry.new_verification_status.value,
            "corroboration_count": entry.corroboration_count,
            "reasons": list(entry.reasons),
            "actor_type": entry.actor_type,
            "actor_label": entry.actor_label,
        }
        if entry.previous_severity is not None:
            item["previous_severity"] = entry.previous_severity.value
        if entry.previous_verification_status is not None:
            item["previous_verification_status"] = (
                entry.previous_verification_status.value
            )
        self._history.put_item(Item=item)

    def list_history(self, incident_id: str) -> list[IncidentHistoryEntry]:
        res = self._history.query(
            KeyConditionExpression=Key("incident_id").eq(incident_id),
            ScanIndexForward=True,
        )
        return [self._to_history(row) for row in res.get("Items", [])]

    @staticmethod
    def _to_incident(item: dict[str, Any]) -> WaterIncident:
        last_notified = item.get("last_notified_severity")
        return WaterIncident(
            incident_id=str(item["incident_id"]),
            locality_id=str(item["locality_id"]),
            ward_name=str(item["ward_name"]),
            neighbourhood=str(item["neighbourhood"]),
            coordinates_label=str(item["coordinates_label"]),
            map_x=float(item["map_x"]),
            map_y=float(item["map_y"]),
            primary_category=IncidentCategory(item["primary_category"]),
            pattern_family=PatternFamily(item["pattern_family"]),
            matched_categories=[
                IncidentCategory(c) for c in item.get("matched_categories", [])
            ],
            cluster_mode=item["cluster_mode"],
            severity=OperationalSeverity(item["severity"]),
            verification_status=VerificationStatus(item["verification_status"]),
            summary=str(item["summary"]),
            corroboration_count=int(item["corroboration_count"]),
            report_count=int(item["report_count"]),
            detection_reasons=[str(r) for r in item.get("detection_reasons", [])],
            window_start=_parse_dt(str(item["window_start"])),
            last_report_at=_parse_dt(str(item["last_report_at"])),
            created_at=_parse_dt(str(item["created_at"])),
            updated_at=_parse_dt(str(item["updated_at"])),
            last_notified_severity=(
                OperationalSeverity(last_notified) if last_notified else None
            ),
            status_note=item.get("status_note"),
        )

    @staticmethod
    def _to_history(item: dict[str, Any]) -> IncidentHistoryEntry:
        prev_sev = item.get("previous_severity")
        prev_ver = item.get("previous_verification_status")
        return IncidentHistoryEntry(
            event_id=str(item["event_id"]),
            incident_id=str(item["incident_id"]),
            changed_at=_parse_dt(str(item["changed_at"])),
            previous_severity=OperationalSeverity(prev_sev) if prev_sev else None,
            new_severity=OperationalSeverity(item["new_severity"]),
            previous_verification_status=(
                VerificationStatus(prev_ver) if prev_ver else None
            ),
            new_verification_status=VerificationStatus(
                item["new_verification_status"]
            ),
            corroboration_count=int(item["corroboration_count"]),
            reasons=[str(r) for r in item.get("reasons", [])],
            actor_type=item["actor_type"],
            actor_label=str(item["actor_label"]),
        )
