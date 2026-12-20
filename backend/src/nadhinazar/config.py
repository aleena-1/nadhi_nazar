"""Environment-driven runtime configuration for NadhiNazar backend."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AppConfig:
    """Configurable thresholds, privacy salts, and AWS resource identifiers."""

    environment: str = "dev"
    aws_region: str = "ap-south-1"
    # Table / bucket / topic identifiers (populated via SAM env vars in AWS)
    localities_table: str = "NadhiNazarLocalities"
    reports_table: str = "NadhiNazarReports"
    incidents_table: str = "NadhiNazarIncidents"
    incident_history_table: str = "NadhiNazarIncidentHistory"
    evidence_bucket: str = ""
    alerts_topic_arn: str = ""
    cors_allowed_origin: str = "*"

    # Privacy & detection parameters
    resident_hash_salt: str = "nadhinazar-local-dev-salt"
    detection_window_minutes: int = 60
    dedup_window_minutes: int = 15
    advisory_min_corroborations: int = 3
    alert_min_corroborations: int = 5
    related_pattern_advisory_min: int = 3
    related_pattern_alert_min: int = 5
    presign_ttl_seconds: int = 300
    max_evidence_bytes: int = 5_242_880

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Load configuration from environment variables with safe defaults."""
        return cls(
            environment=os.getenv("ENVIRONMENT_NAME", "dev"),
            aws_region=os.getenv("AWS_REGION", "ap-south-1"),
            localities_table=os.getenv("LOCALITIES_TABLE", "NadhiNazarLocalities"),
            reports_table=os.getenv("REPORTS_TABLE", "NadhiNazarReports"),
            incidents_table=os.getenv("INCIDENTS_TABLE", "NadhiNazarIncidents"),
            incident_history_table=os.getenv(
                "INCIDENT_HISTORY_TABLE", "NadhiNazarIncidentHistory"
            ),
            evidence_bucket=os.getenv("EVIDENCE_BUCKET", ""),
            alerts_topic_arn=os.getenv("ALERTS_TOPIC_ARN", ""),
            cors_allowed_origin=os.getenv("CORS_ALLOWED_ORIGIN", "*"),
            resident_hash_salt=os.getenv(
                "RESIDENT_HASH_SALT", "nadhinazar-local-dev-salt"
            ),
            detection_window_minutes=int(os.getenv("DETECTION_WINDOW_MINUTES", "60")),
            dedup_window_minutes=int(os.getenv("DEDUP_WINDOW_MINUTES", "15")),
            advisory_min_corroborations=int(
                os.getenv("ADVISORY_MIN_CORROBORATIONS", "3")
            ),
            alert_min_corroborations=int(os.getenv("ALERT_MIN_CORROBORATIONS", "5")),
            related_pattern_advisory_min=int(
                os.getenv("RELATED_PATTERN_ADVISORY_MIN", "3")
            ),
            related_pattern_alert_min=int(
                os.getenv("RELATED_PATTERN_ALERT_MIN", "5")
            ),
            presign_ttl_seconds=int(os.getenv("PRESIGN_TTL_SECONDS", "300")),
            max_evidence_bytes=int(os.getenv("MAX_EVIDENCE_BYTES", "5242880")),
        )
