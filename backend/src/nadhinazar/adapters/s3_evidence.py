"""Amazon S3 pre-signed URL adapter for optional resident photo evidence."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import boto3


class S3EvidenceStorage:
    def __init__(
        self,
        bucket_name: str,
        ttl_seconds: int = 300,
        s3_client: Any | None = None,
    ) -> None:
        self._bucket_name = bucket_name
        self._ttl_seconds = ttl_seconds
        self._client = s3_client or boto3.client("s3")

    def create_presigned_upload(
        self,
        locality_id: str,
        content_type: str,
        size_bytes: int,
    ) -> dict[str, str | int]:
        if not self._bucket_name:
            raise RuntimeError("EVIDENCE_BUCKET is not configured.")

        ext = content_type.split("/")[-1].replace("jpeg", "jpg")
        s3_key = f"evidence/{locality_id}/{uuid4().hex}.{ext}"

        upload_url = self._client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": self._bucket_name,
                "Key": s3_key,
                "ContentType": content_type,
            },
            ExpiresIn=self._ttl_seconds,
        )
        return {
            "upload_url": upload_url,
            "s3_key": s3_key,
            "expires_in_seconds": self._ttl_seconds,
            "max_bytes": size_bytes,
        }
