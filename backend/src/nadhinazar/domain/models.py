"""Pure domain models, privacy helpers, and category pattern definitions."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Literal


class IncidentCategory(str, Enum):
    TURBIDITY = "turbidity"
    PRESSURE_DROP = "pressure-drop"
    CONTAMINATION_ODOR = "contamination-odor"
    SUPPLY_OUTAGE = "supply-outage"
    PIPELINE_LEAK = "pipeline-leak"


class OperationalSeverity(str, Enum):
    WATCH = "watch"
    ADVISORY = "advisory"
    ALERT = "alert"
    RESOLVED = "resolved"


class VerificationStatus(str, Enum):
    SUSPECTED = "suspected"
    VERIFIED = "verified"
    DISMISSED = "dismissed"


class PatternFamily(str, Enum):
    WATER_QUALITY = "water-quality-anomaly"
    DISTRIBUTION_DISRUPTION = "distribution-disruption"


CATEGORY_LABELS: dict[IncidentCategory, str] = {
    IncidentCategory.TURBIDITY: "Silt & Turbidity Spike",
    IncidentCategory.PRESSURE_DROP: "Distribution Pressure Drop",
    IncidentCategory.CONTAMINATION_ODOR: "Chemical / Chlorine Anomaly",
    IncidentCategory.SUPPLY_OUTAGE: "Unscheduled Supply Outage",
    IncidentCategory.PIPELINE_LEAK: "Surface Main Leak",
}

CATEGORY_PATTERN_FAMILY: dict[IncidentCategory, PatternFamily] = {
    IncidentCategory.TURBIDITY: PatternFamily.WATER_QUALITY,
    IncidentCategory.CONTAMINATION_ODOR: PatternFamily.WATER_QUALITY,
    IncidentCategory.PRESSURE_DROP: PatternFamily.DISTRIBUTION_DISRUPTION,
    IncidentCategory.SUPPLY_OUTAGE: PatternFamily.DISTRIBUTION_DISRUPTION,
    IncidentCategory.PIPELINE_LEAK: PatternFamily.DISTRIBUTION_DISRUPTION,
}

PATTERN_FAMILY_LABELS: dict[PatternFamily, str] = {
    PatternFamily.WATER_QUALITY: "Water Quality Pattern (Turbidity / Odor)",
    PatternFamily.DISTRIBUTION_DISRUPTION: "Distribution Disruption Pattern (Pressure / Outage / Leak)",
}

SEVERITY_RANK: dict[OperationalSeverity, int] = {
    OperationalSeverity.WATCH: 1,
    OperationalSeverity.ADVISORY: 2,
    OperationalSeverity.ALERT: 3,
    OperationalSeverity.RESOLVED: 4,
}


def utc_now() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive or offset datetimes to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def hash_resident_identifier(raw_identifier: str, salt: str) -> str:
    """Produce a one-way privacy-safe resident token hash."""
    normalized = raw_identifier.strip().lower()
    digest = hashlib.sha256(f"{salt}:{normalized}".encode("utf-8")).hexdigest()
    return f"res_{digest[:24]}"


def compute_dedup_bucket(observed_at: datetime, dedup_window_minutes: int) -> str:
    """Compute a deterministic time-bucket string for duplicate suppression."""
    utc_dt = ensure_utc(observed_at)
    epoch_seconds = int(utc_dt.timestamp())
    bucket_seconds = max(60, dedup_window_minutes * 60)
    bucket_index = epoch_seconds // bucket_seconds
    return f"b{bucket_index}"


def build_dedup_key(
    locality_id: str,
    category: IncidentCategory,
    resident_hash: str,
    observed_at: datetime,
    dedup_window_minutes: int,
) -> str:
    """Build deterministic deduplication key for (locality, category, resident, bucket)."""
    bucket = compute_dedup_bucket(observed_at, dedup_window_minutes)
    return f"{locality_id}#{category.value}#{resident_hash}#{bucket}"


@dataclass(frozen=True)
class Locality:
    locality_id: str
    ward_id: str
    ward_name: str
    neighbourhood: str
    coordinates_label: str
    map_x: float
    map_y: float
    active: bool = True


@dataclass
class WaterReport:
    report_id: str
    locality_id: str
    category: IncidentCategory
    summary: str
    resident_hash: str
    dedup_key: str
    observed_at: datetime
    created_at: datetime
    photo_s3_key: str | None = None
    incident_id: str | None = None


@dataclass
class WaterIncident:
    incident_id: str
    locality_id: str
    ward_name: str
    neighbourhood: str
    coordinates_label: str
    map_x: float
    map_y: float
    primary_category: IncidentCategory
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
    last_notified_severity: OperationalSeverity | None = None
    status_note: str | None = None


@dataclass(frozen=True)
class IncidentHistoryEntry:
    event_id: str
    incident_id: str
    changed_at: datetime
    previous_severity: OperationalSeverity | None
    new_severity: OperationalSeverity
    previous_verification_status: VerificationStatus | None
    new_verification_status: VerificationStatus
    corroboration_count: int
    reasons: list[str] = field(default_factory=list)
    actor_type: Literal["system_detector", "ward_steward"] = "system_detector"
    actor_label: str = "Automated Detection Engine"
