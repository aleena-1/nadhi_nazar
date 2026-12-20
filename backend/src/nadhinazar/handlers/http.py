"""API Gateway HTTP helpers, structured logging, and error mapping for Direct Lambda handlers."""

from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import ValidationError

from ..config import AppConfig
from ..domain.errors import (
    IncidentNotFoundError,
    InvalidInputError,
    LocalityNotFoundError,
    PermissionDeniedError,
)

logger = logging.getLogger("nadhinazar")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


def log_structured(event_name: str, **fields: Any) -> None:
    """Emit structured JSON logs to CloudWatch without PII."""
    payload = {"event": event_name, **fields}
    logger.info(json.dumps(payload, default=str))


def json_response(
    status_code: int,
    body: dict[str, Any],
    config: AppConfig,
) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": config.cors_allowed_origin,
            "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Api-Key",
            "Access-Control-Allow-Methods": "GET,POST,PATCH,OPTIONS",
        },
        "body": json.dumps(body, default=str),
    }


def parse_json_body(event: dict[str, Any]) -> dict[str, Any]:
    raw_body = event.get("body")
    if raw_body is None or raw_body == "":
        return {}
    if isinstance(raw_body, dict):
        return raw_body
    try:
        parsed = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise InvalidInputError("Request body must be valid JSON.") from exc
    if not isinstance(parsed, dict):
        raise InvalidInputError("Request body must be a JSON object.")
    return parsed


def query_params(event: dict[str, Any]) -> dict[str, str]:
    params = event.get("queryStringParameters") or {}
    return {str(k): str(v) for k, v in params.items() if v is not None}


def path_param(event: dict[str, Any], name: str) -> str:
    params = event.get("pathParameters") or {}
    value = params.get(name)
    if not value:
        raise InvalidInputError(f"Missing path parameter '{name}'.")
    return str(value)


def handle_exception(exc: Exception, config: AppConfig) -> dict[str, Any]:
    if isinstance(exc, ValidationError):
        return json_response(
            422,
            {"error": "validation_error", "details": exc.errors()},
            config,
        )
    if isinstance(exc, InvalidInputError):
        return json_response(400, {"error": "invalid_input", "message": str(exc)}, config)
    if isinstance(exc, (LocalityNotFoundError, IncidentNotFoundError)):
        return json_response(404, {"error": "not_found", "message": str(exc)}, config)
    if isinstance(exc, PermissionDeniedError):
        return json_response(403, {"error": "forbidden", "message": str(exc)}, config)

    log_structured("unhandled_error", error_type=type(exc).__name__)
    return json_response(
        500,
        {"error": "internal_error", "message": "Unexpected server error."},
        config,
    )


def require_staff_group(event: dict[str, Any], allowed_groups: set[str]) -> None:
    """Require a Cognito group when API Gateway supplies an authorizer context.

    Local direct-handler tests intentionally omit requestContext, so local development
    remains usable without Cognito. Deployed API Gateway requests include claims and
    must carry one of the configured staff groups.
    """
    request_context = event.get("requestContext")
    if not request_context:
        return
    authorizer = request_context.get("authorizer") or {}
    claims = authorizer.get("claims") or authorizer
    raw_groups = claims.get("cognito:groups", "") if isinstance(claims, dict) else ""
    groups = {group.strip() for group in str(raw_groups).split(",") if group.strip()}
    if not groups.intersection(allowed_groups):
        raise PermissionDeniedError("A steward or authority role is required for this action.")
