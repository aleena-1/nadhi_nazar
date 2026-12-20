"""AWS Lambda module-level entrypoints wired from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from ..adapters.memory_repo import (
    InMemoryEvidenceStorage,
    InMemoryIncidentRepository,
    InMemoryLocalityRepository,
    InMemoryNotificationPublisher,
    InMemoryReportRepository,
)
from ..config import AppConfig
from ..services.evidence_service import EvidenceService
from ..services.incident_detection_service import IncidentDetectionService
from ..services.incident_service import IncidentService
from ..services.report_service import ReportService
from .evidence import make_presign_evidence_handler
from .health import health_handler, make_list_localities_handler
from .incidents import (
    make_detect_incidents_handler,
    make_get_incident_detail_handler,
    make_list_incidents_handler,
    make_update_incident_status_handler,
)
from .reports import make_create_report_handler, make_list_reports_handler


@lru_cache(maxsize=1)
def _build_container() -> dict[str, Any]:
    config = AppConfig.from_env()
    backend_mode = os.getenv("STORAGE_BACKEND", "aws").lower()

    if backend_mode == "memory":
        localities = InMemoryLocalityRepository()
        reports = InMemoryReportRepository()
        incidents = InMemoryIncidentRepository()
        notifier = InMemoryNotificationPublisher()
        evidence_storage = InMemoryEvidenceStorage(
            bucket_name=config.evidence_bucket or "nadhinazar-local-evidence",
            ttl_seconds=config.presign_ttl_seconds,
        )
    else:
        from ..adapters.dynamodb_repo import (
            DynamoDBIncidentRepository,
            DynamoDBLocalityRepository,
            DynamoDBReportRepository,
        )
        from ..adapters.s3_evidence import S3EvidenceStorage
        from ..adapters.sns_notifier import SnsNotificationPublisher

        localities = DynamoDBLocalityRepository(config.localities_table)
        reports = DynamoDBReportRepository(config.reports_table)
        incidents = DynamoDBIncidentRepository(
            config.incidents_table, config.incident_history_table
        )
        notifier = SnsNotificationPublisher(config.alerts_topic_arn)
        evidence_storage = S3EvidenceStorage(
            bucket_name=config.evidence_bucket,
            ttl_seconds=config.presign_ttl_seconds,
        )

    detector = IncidentDetectionService(
        config=config,
        locality_repo=localities,
        report_repo=reports,
        incident_repo=incidents,
        notifier=notifier,
    )
    report_service = ReportService(
        config=config,
        locality_repo=localities,
        report_repo=reports,
        incident_detector=detector,
    )
    incident_service = IncidentService(
        locality_repo=localities,
        incident_repo=incidents,
        notifier=notifier,
    )
    evidence_service = EvidenceService(
        config=config,
        locality_repo=localities,
        evidence_storage=evidence_storage,
    )

    return {
        "config": config,
        "list_localities": make_list_localities_handler(incident_service, config),
        "create_report": make_create_report_handler(report_service, config),
        "list_reports": make_list_reports_handler(report_service, config),
        "detect_incidents": make_detect_incidents_handler(detector, config),
        "list_incidents": make_list_incidents_handler(incident_service, config),
        "get_incident_detail": make_get_incident_detail_handler(
            incident_service, config
        ),
        "update_incident_status": make_update_incident_status_handler(
            incident_service, config
        ),
        "presign_evidence": make_presign_evidence_handler(evidence_service, config),
    }


def health(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return health_handler(event, context, config=_build_container()["config"])


def list_localities(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return _build_container()["list_localities"](event, context)


def create_report(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return _build_container()["create_report"](event, context)


def list_reports(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return _build_container()["list_reports"](event, context)


def detect_incidents(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return _build_container()["detect_incidents"](event, context)


def list_incidents(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return _build_container()["list_incidents"](event, context)


def get_incident_detail(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return _build_container()["get_incident_detail"](event, context)


def update_incident_status(
    event: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    return _build_container()["update_incident_status"](event, context)


def presign_evidence(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    return _build_container()["presign_evidence"](event, context)
