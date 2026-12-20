"""Pydantic schemas for incident retrieval, detection triggers, and status updates."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator

from ..domain.models import (
    CATEGORY_LABELS,
    IncidentCategory,
    IncidentHistoryEntry,
    Locality,
    OperationalSeverity,
    PatternFamily,
    VerificationStatus,
    WaterIncident,
)


class LocalityResponse(BaseModel):
    locality_id: str
    ward_id: str
    ward_name: str
    neighbourhood: str
    coordinates_label: str
    map_x: float
    map_y: float

    @classmethod
    def from_domain(cls, loc: Locality) -> "LocalityResponse":
        return cls(
            locality_id=loc.locality_id,
            ward_id=loc.ward_id,
            ward_name=loc.ward_name,
            neighbourhood=loc.neighbourhood,
            coordinates_label=loc.coordinates_label,
            map_x=loc.map_x,
            map_y=loc.map_y,
        )


class IncidentResponse(BaseModel):
    id: str
    locality_id: str
    ward_name: str
    neighbourhood: str
    coordinates_label: str
    map_x: float
    map_y: float
    category: IncidentCategory
    category_label: str
    pattern_family: PatternFamily
    matched_categories: list[IncidentCategory]
    cluster_mode: Literal["same_category", "related_category_pattern"]
    severity: OperationalSeverity
    verification_status: VerificationStatus
    summary: str
    corroboration_count: int
    report_count: int
    detection_reasons: list[str]
    window_start: datetime
    last_report_at: datetime
    created_at: datetime
    updated_at: datetime
    status_note: str | None = None

    @classmethod
    def from_domain(cls, inc: WaterIncident) -> "IncidentResponse":
        return cls(
            id=inc.incident_id,
            locality_id=inc.locality_id,
            ward_name=inc.ward_name,
            neighbourhood=inc.neighbourhood,
            coordinates_label=inc.coordinates_label,
            map_x=inc.map_x,
            map_y=inc.map_y,
            category=inc.primary_category,
            category_label=CATEGORY_LABELS[inc.primary_category],
            pattern_family=inc.pattern_family,
            matched_categories=list(inc.matched_categories),
            cluster_mode=inc.cluster_mode,
            severity=inc.severity,
            verification_status=inc.verification_status,
            summary=inc.summary,
            corroboration_count=inc.corroboration_count,
            report_count=inc.report_count,
            detection_reasons=list(inc.detection_reasons),
            window_start=inc.window_start,
            last_report_at=inc.last_report_at,
            created_at=inc.created_at,
            updated_at=inc.updated_at,
            status_note=inc.status_note,
        )


class IncidentHistoryResponse(BaseModel):
    event_id: str
    incident_id: str
    changed_at: datetime
    previous_severity: OperationalSeverity | None
    new_severity: OperationalSeverity
    previous_verification_status: VerificationStatus | None
    new_verification_status: VerificationStatus
    corroboration_count: int
    reasons: list[str]
    actor_type: str
    actor_label: str

    @classmethod
    def from_domain(cls, entry: IncidentHistoryEntry) -> "IncidentHistoryResponse":
        return cls(
            event_id=entry.event_id,
            incident_id=entry.incident_id,
            changed_at=entry.changed_at,
            previous_severity=entry.previous_severity,
            new_severity=entry.new_severity,
            previous_verification_status=entry.previous_verification_status,
            new_verification_status=entry.new_verification_status,
            corroboration_count=entry.corroboration_count,
            reasons=list(entry.reasons),
            actor_type=entry.actor_type,
            actor_label=entry.actor_label,
        )


class IncidentDetailResponse(BaseModel):
    incident: IncidentResponse
    history: list[IncidentHistoryResponse]


class DetectIncidentRequest(BaseModel):
    locality_id: str = Field(..., min_length=3, max_length=80)
    category: IncidentCategory
    as_of: datetime | None = None


class UpdateIncidentStatusRequest(BaseModel):
    severity: OperationalSeverity | None = None
    verification_status: VerificationStatus | None = None
    reason: str = Field(..., min_length=5, max_length=400)
    actor_label: str = Field(default="Ward Steward", min_length=2, max_length=80)

    @field_validator("reason", "actor_label")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned
