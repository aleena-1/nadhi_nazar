"""Direct Lambda handlers for incident detection, retrieval, and status management."""

from __future__ import annotations

from typing import Any

from ..config import AppConfig
from ..domain.errors import InvalidInputError
from ..domain.models import OperationalSeverity
from ..schemas.incident import (
    DetectIncidentRequest,
    IncidentDetailResponse,
    IncidentHistoryResponse,
    IncidentResponse,
    UpdateIncidentStatusRequest,
)
from ..services.incident_detection_service import IncidentDetectionService
from ..services.incident_service import IncidentService
from .http import (
    handle_exception,
    json_response,
    log_structured,
    parse_json_body,
    path_param,
    query_params,
    require_staff_group,
)


def make_detect_incidents_handler(
    detection_service: IncidentDetectionService,
    config: AppConfig,
):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            payload = parse_json_body(event)
            req = DetectIncidentRequest.model_validate(payload)
            result = detection_service.detect_for_locality(
                locality_id=req.locality_id,
                category=req.category,
                as_of=req.as_of,
            )
            log_structured(
                "incident_detected",
                locality_id=req.locality_id,
                incident_id=result.incident.incident_id,
                transition=result.transition,
                corroboration_count=result.incident.corroboration_count,
            )
            return json_response(
                200,
                {
                    "incident": IncidentResponse.from_domain(result.incident).model_dump(
                        mode="json"
                    ),
                    "transition": result.transition,
                    "evaluated_reports": result.evaluated_reports,
                    "notification_dispatched": result.notification_dispatched,
                },
                config,
            )
        except Exception as exc:
            return handle_exception(exc, config)

    return handler


def make_list_incidents_handler(incident_service: IncidentService, config: AppConfig):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            params = query_params(event)
            raw_sev = params.get("severity")
            severity = (
                OperationalSeverity(raw_sev)
                if raw_sev and raw_sev != "all"
                else None
            )
            locality_id = params.get("locality_id")
            limit = int(params.get("limit", "50"))

            incidents = incident_service.list_incidents(
                severity=severity,
                locality_id=locality_id,
                limit=limit,
            )
            items = [
                IncidentResponse.from_domain(inc).model_dump(mode="json")
                for inc in incidents
            ]
            return json_response(200, {"items": items, "count": len(items)}, config)
        except ValueError as exc:
            return handle_exception(InvalidInputError(str(exc)), config)
        except Exception as exc:
            return handle_exception(exc, config)

    return handler


def make_get_incident_detail_handler(
    incident_service: IncidentService,
    config: AppConfig,
):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            incident_id = path_param(event, "incident_id")
            incident, history = incident_service.get_incident_detail(incident_id)
            dto = IncidentDetailResponse(
                incident=IncidentResponse.from_domain(incident),
                history=[IncidentHistoryResponse.from_domain(h) for h in history],
            )
            return json_response(200, dto.model_dump(mode="json"), config)
        except Exception as exc:
            return handle_exception(exc, config)

    return handler


def make_update_incident_status_handler(
    incident_service: IncidentService,
    config: AppConfig,
):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            require_staff_group(event, {"steward", "authority"})
            incident_id = path_param(event, "incident_id")
            payload = parse_json_body(event)
            req = UpdateIncidentStatusRequest.model_validate(payload)
            incident, entry, notified = incident_service.update_status(incident_id, req)
            log_structured(
                "incident_status_updated",
                incident_id=incident.incident_id,
                severity=incident.severity.value,
                verification_status=incident.verification_status.value,
                notified=notified,
            )
            return json_response(
                200,
                {
                    "incident": IncidentResponse.from_domain(incident).model_dump(
                        mode="json"
                    ),
                    "history_entry": IncidentHistoryResponse.from_domain(
                        entry
                    ).model_dump(mode="json"),
                    "notification_dispatched": notified,
                },
                config,
            )
        except Exception as exc:
            return handle_exception(exc, config)

    return handler
