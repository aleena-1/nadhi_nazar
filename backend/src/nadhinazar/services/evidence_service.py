"""Service for validating and issuing S3 pre-signed photo evidence uploads."""

from __future__ import annotations

from ..config import AppConfig
from ..domain.errors import InvalidInputError, LocalityNotFoundError
from ..ports.repositories import EvidenceStorage, LocalityRepository
from ..schemas.evidence import PresignEvidenceRequest, PresignEvidenceResponse


class EvidenceService:
    def __init__(
        self,
        config: AppConfig,
        locality_repo: LocalityRepository,
        evidence_storage: EvidenceStorage,
    ) -> None:
        self._config = config
        self._localities = locality_repo
        self._storage = evidence_storage

    def create_presigned_upload(
        self, request: PresignEvidenceRequest
    ) -> PresignEvidenceResponse:
        locality = self._localities.get_by_id(request.locality_id)
        if locality is None or not locality.active:
            raise LocalityNotFoundError(f"Unknown or inactive locality: {request.locality_id}")

        if request.size_bytes > self._config.max_evidence_bytes:
            raise InvalidInputError(
                f"Evidence file exceeds max allowed size ({self._config.max_evidence_bytes} bytes)."
            )

        payload = self._storage.create_presigned_upload(
            locality_id=request.locality_id,
            content_type=request.content_type,
            size_bytes=request.size_bytes,
        )
        return PresignEvidenceResponse(
            upload_url=str(payload["upload_url"]),
            s3_key=str(payload["s3_key"]),
            expires_in_seconds=int(payload["expires_in_seconds"]),
            max_bytes=int(payload["max_bytes"]),
        )
