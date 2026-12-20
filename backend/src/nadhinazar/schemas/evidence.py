"""Pydantic schemas for S3 pre-signed evidence upload requests."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


AllowedImageMime = Literal["image/jpeg", "image/png", "image/webp"]


class PresignEvidenceRequest(BaseModel):
    locality_id: str = Field(..., min_length=3, max_length=80)
    content_type: AllowedImageMime
    size_bytes: int = Field(..., ge=1, le=5_242_880)

    @field_validator("locality_id")
    @classmethod
    def strip_locality(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or ".." in cleaned or "/" in cleaned:
            raise ValueError("Invalid locality_id for evidence key prefix.")
        return cleaned


class PresignEvidenceResponse(BaseModel):
    upload_url: str
    s3_key: str
    expires_in_seconds: int
    max_bytes: int
