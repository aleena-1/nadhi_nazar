"""Amazon SNS publisher adapter for neighbourhood water alerts."""

from __future__ import annotations

import json
from typing import Any

import boto3

from ..domain.models import CATEGORY_LABELS, WaterIncident


class SnsNotificationPublisher:
    def __init__(self, topic_arn: str, sns_client: Any | None = None) -> None:
        self._topic_arn = topic_arn
        self._client = sns_client or boto3.client("sns")

    def publish_incident_event(
        self,
        incident: WaterIncident,
        event_kind: str,
        reasons: list[str],
    ) -> bool:
        if not self._topic_arn:
            return False

        subject = (
            f"[NadhiNazar {incident.severity.value.upper()}] "
            f"{incident.ward_name} - {CATEGORY_LABELS[incident.primary_category]}"
        )[:100]

        payload = {
            "event_kind": event_kind,
            "incident_id": incident.incident_id,
            "locality_id": incident.locality_id,
            "ward_name": incident.ward_name,
            "neighbourhood": incident.neighbourhood,
            "severity": incident.severity.value,
            "verification_status": incident.verification_status.value,
            "corroboration_count": incident.corroboration_count,
            "reasons": reasons,
            "summary": incident.summary,
        }

        self._client.publish(
            TopicArn=self._topic_arn,
            Subject=subject,
            Message=json.dumps(payload),
            MessageAttributes={
                "locality_id": {
                    "DataType": "String",
                    "StringValue": incident.locality_id,
                },
                "severity": {
                    "DataType": "String",
                    "StringValue": incident.severity.value,
                },
                "verification_status": {
                    "DataType": "String",
                    "StringValue": incident.verification_status.value,
                },
            },
        )
        return True
