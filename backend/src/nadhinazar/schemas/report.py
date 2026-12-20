"""Pydantic schemas for report creation and retrieval."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field, field_validator

from ..domain.models import CATEGORY_LABELS, IncidentCategory, WaterReport


class CreateReportRequest(BaseModel):
    locality_id: str = Field(..., min_length=3, max_length=80)
    category: IncidentCategory
    summary: str = Field(..., min_length=5, max_length=500)
    resident_token: str = Field(..., min_length=4, max_length=128)
    photo_s3_key: str | None = Field(default=None, max_length=256)
    observed_at: datetime | None = None

    @field_validator("locality_id", "summary", "resident_token")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned

    @field_validator("photo_s3_key")
    @classmethod
    def validate_photo_key(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if ".." in cleaned or cleaned.startswith("/"):
            raise ValueError("Invalid photo_s3_key path.")
        return cleaned


class ReportResponse(BaseModel):
    report_id: str
    locality_id: str
    category: IncidentCategory
    category_label: str
    summary: str
    observed_at: datetime
    created_at: datetime
    photo_s3_key: str | None = None
    incident_id: str | None = None

    @classmethod
    def from_domain(cls, report: WaterReport) -> "ReportResponse":
        return cls(
            report_id=report.report_id,
            locality_id=report.locality_id,
            category=report.category,
            category_label=CATEGORY_LABELS[report.category],
            summary=report.summary,
            observed_at=report.observed_at,
            created_at=report.created_at,
            photo_s3_key=report.photo_s3_key,
            incident_id=report.incident_id,
        )
