"""Health and locality read Lambda handlers."""

from __future__ import annotations

from typing import Any

from ..config import AppConfig
from ..schemas.incident import LocalityResponse
from ..services.incident_service import IncidentService
from .http import handle_exception, json_response, log_structured


def health_handler(
    event: dict[str, Any],
    context: Any = None,
    *,
    config: AppConfig | None = None,
) -> dict[str, Any]:
    cfg = config or AppConfig.from_env()
    log_structured("health_check", environment=cfg.environment)
    return json_response(
        200,
        {
            "status": "ok",
            "service": "nadhinazar-api",
            "environment": cfg.environment,
        },
        cfg,
    )


def make_list_localities_handler(
    incident_service: IncidentService,
    config: AppConfig,
):
    def handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
        try:
            items = [
                LocalityResponse.from_domain(loc).model_dump(mode="json")
                for loc in incident_service.list_localities()
            ]
            return json_response(200, {"items": items, "count": len(items)}, config)
        except Exception as exc:
            return handle_exception(exc, config)

    return handler
