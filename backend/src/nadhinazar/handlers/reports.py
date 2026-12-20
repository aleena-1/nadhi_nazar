"""Direct Lambda handlers for report creation and retrieval."""

from __future__ import annotations

from typing import Any

from ..config import AppConfig
from ..domain.errors import InvalidInputError
from ..domain.models import IncidentCategory
from ..schemas.incident import IncidentResponse
from ..schemas.report import CreateReportRequest, ReportResponse
from ..services.report_service import ReportService
from .http import (
    handle_exception,
    json_response,
    log_structured,
    parse_json_body,
    query_params,
)


def make_create_report_handler(report_service: ReportService, config: AppConfig):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            payload = parse_json_body(event)
            req = CreateReportRequest.model_validate(payload)
            result = report_service.submit_report(req)

            status_code = 200 if result.duplicate_suppressed else 201
            log_structured(
                "report_processed",
                locality_id=req.locality_id,
                category=req.category.value,
                duplicate_suppressed=result.duplicate_suppressed,
                incident_id=result.incident.incident_id if result.incident else None,
            )
            return json_response(
                status_code,
                {
                    "report": ReportResponse.from_domain(result.report).model_dump(
                        mode="json"
                    ),
                    "duplicate_suppressed": result.duplicate_suppressed,
                    "incident": (
                        IncidentResponse.from_domain(result.incident).model_dump(
                            mode="json"
                        )
                        if result.incident
                        else None
                    ),
                    "notification_dispatched": result.notification_dispatched,
                },
                config,
            )
        except Exception as exc:
            return handle_exception(exc, config)

    return handler


def make_list_reports_handler(report_service: ReportService, config: AppConfig):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            params = query_params(event)
            locality_id = params.get("locality_id")
            if not locality_id:
                raise InvalidInputError("Query parameter 'locality_id' is required.")

            raw_cat = params.get("category")
            category = IncidentCategory(raw_cat) if raw_cat else None
            since_minutes = int(params.get("since_minutes", "120"))
            limit = int(params.get("limit", "25"))

            reports = report_service.list_reports(
                locality_id=locality_id,
                category=category,
                since_minutes=since_minutes,
                limit=limit,
            )
            items = [
                ReportResponse.from_domain(r).model_dump(mode="json") for r in reports
            ]
            return json_response(200, {"items": items, "count": len(items)}, config)
        except ValueError as exc:
            return handle_exception(InvalidInputError(str(exc)), config)
        except Exception as exc:
            return handle_exception(exc, config)

    return handler
