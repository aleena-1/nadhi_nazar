"""Pure deterministic neighbourhood incident detection algorithm."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from .models import (
    CATEGORY_LABELS,
    CATEGORY_PATTERN_FAMILY,
    PATTERN_FAMILY_LABELS,
    SEVERITY_RANK,
    IncidentCategory,
    Locality,
    OperationalSeverity,
    PatternFamily,
    VerificationStatus,
    WaterReport,
    ensure_utc,
)


@dataclass(frozen=True)
class DetectionThresholds:
    detection_window_minutes: int = 60
    advisory_min_corroborations: int = 3
    alert_min_corroborations: int = 5
    related_pattern_advisory_min: int = 3
    related_pattern_alert_min: int = 5


@dataclass(frozen=True)
class DetectionEvaluation:
    locality_id: str
    pattern_family: PatternFamily
    primary_category: IncidentCategory
    matched_categories: list[IncidentCategory]
    cluster_mode: Literal["same_category", "related_category_pattern"]
    severity: OperationalSeverity
    verification_status: VerificationStatus
    corroboration_count: int
    report_count: int
    detection_reasons: list[str]
    window_start: datetime
    last_report_at: datetime
    representative_summary: str
    report_ids: list[str]


def evaluate_cluster(
    locality: Locality,
    trigger_category: IncidentCategory,
    reports_in_window: list[WaterReport],
    thresholds: DetectionThresholds,
) -> DetectionEvaluation:
    """Deterministically evaluate reports within a locality + time window + pattern family."""
    pattern_family = CATEGORY_PATTERN_FAMILY[trigger_category]
    family_reports = [
        r
        for r in reports_in_window
        if CATEGORY_PATTERN_FAMILY[r.category] == pattern_family
    ]
    if not family_reports:
        raise ValueError("evaluate_cluster requires at least one matching report.")

    # Order chronologically so window bounds and primary summary are deterministic.
    ordered = sorted(
        family_reports,
        key=lambda r: (ensure_utc(r.observed_at), r.report_id),
    )

    unique_residents = {r.resident_hash for r in ordered}
    corroboration_count = len(unique_residents)
    report_count = len(ordered)

    # Preserve deterministic order of categories encountered (trigger first if present).
    seen_categories: list[IncidentCategory] = []
    for r in ordered:
        if r.category not in seen_categories:
            seen_categories.append(r.category)
    seen_categories.sort(key=lambda c: c.value)

    cluster_mode: Literal["same_category", "related_category_pattern"] = (
        "same_category" if len(seen_categories) == 1 else "related_category_pattern"
    )

    if cluster_mode == "same_category":
        advisory_min = thresholds.advisory_min_corroborations
        alert_min = thresholds.alert_min_corroborations
    else:
        advisory_min = thresholds.related_pattern_advisory_min
        alert_min = thresholds.related_pattern_alert_min

    if corroboration_count >= alert_min:
        severity = OperationalSeverity.ALERT
    elif corroboration_count >= advisory_min:
        severity = OperationalSeverity.ADVISORY
    else:
        severity = OperationalSeverity.WATCH

    # Select dominant category by resident count (tie-broken by category value).
    residents_by_cat: dict[IncidentCategory, set[str]] = {}
    for r in ordered:
        residents_by_cat.setdefault(r.category, set()).add(r.resident_hash)
    primary_category = sorted(
        residents_by_cat.keys(),
        key=lambda c: (-len(residents_by_cat[c]), c.value),
    )[0]

    category_names = ", ".join(CATEGORY_LABELS[c] for c in seen_categories)
    reasons: list[str] = []
    if cluster_mode == "same_category":
        reasons.append(
            f"{corroboration_count} distinct "
            f"{'resident' if corroboration_count == 1 else 'residents'} in "
            f"{locality.ward_name} reported {category_names} within "
            f"{thresholds.detection_window_minutes} minutes (same-category cluster)."
        )
    else:
        reasons.append(
            f"{corroboration_count} distinct "
            f"{'resident' if corroboration_count == 1 else 'residents'} in "
            f"{locality.ward_name} reported related signals ({category_names}) "
            f"matching {PATTERN_FAMILY_LABELS[pattern_family]} within "
            f"{thresholds.detection_window_minutes} minutes."
        )

    if severity == OperationalSeverity.ALERT:
        reasons.append(
            f"Escalated to Alert because distinct corroborations ({corroboration_count}) "
            f"reached the Alert threshold ({alert_min})."
        )
    elif severity == OperationalSeverity.ADVISORY:
        reasons.append(
            f"Escalated to Advisory because distinct corroborations ({corroboration_count}) "
            f"reached the Advisory threshold ({advisory_min})."
        )
    else:
        reasons.append(
            f"Held at Watch until at least {advisory_min} distinct residents corroborate "
            f"within {thresholds.detection_window_minutes} minutes."
        )

    reasons.append(
        "Verification status remains 'suspected' until verified by a ward steward or utility check."
    )

    return DetectionEvaluation(
        locality_id=locality.locality_id,
        pattern_family=pattern_family,
        primary_category=primary_category,
        matched_categories=seen_categories,
        cluster_mode=cluster_mode,
        severity=severity,
        verification_status=VerificationStatus.SUSPECTED,
        corroboration_count=corroboration_count,
        report_count=report_count,
        detection_reasons=reasons,
        window_start=ensure_utc(ordered[0].observed_at),
        last_report_at=ensure_utc(ordered[-1].observed_at),
        representative_summary=ordered[-1].summary,
        report_ids=[r.report_id for r in ordered],
    )


def monotonic_severity(
    current: OperationalSeverity,
    proposed: OperationalSeverity,
) -> OperationalSeverity:
    """Never automatically downgrade an open incident when new reports arrive."""
    if current == OperationalSeverity.RESOLVED:
        return current
    return proposed if SEVERITY_RANK[proposed] >= SEVERITY_RANK[current] else current
