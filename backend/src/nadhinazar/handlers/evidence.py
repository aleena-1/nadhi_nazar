"""Direct Lambda handler for S3 pre-signed resident photo evidence URLs."""

from __future__ import annotations

from typing import Any

from ..config import AppConfig
from ..schemas.evidence import PresignEvidenceRequest
from ..services.evidence_service import EvidenceService
from .http import handle_exception, json_response, log_structured, parse_json_body


def make_presign_evidence_handler(
    evidence_service: EvidenceService,
    config: AppConfig,
):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            payload = parse_json_body(event)
            req = PresignEvidenceRequest.model_validate(payload)
            res = evidence_service.create_presigned_upload(req)
            log_structured(
                "evidence_presigned",
                locality_id=req.locality_id,
                content_type=req.content_type,
            )
            return json_response(200, res.model_dump(mode="json"), config)
        except Exception as exc:
            return handle_exception(exc, config)

    return handler
