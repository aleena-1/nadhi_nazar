"""Local FastAPI application entrypoint reusing shared services and in-memory repositories."""

from __future__ import annotations

from urllib.parse import quote

from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .adapters.memory_repo import (
    InMemoryEvidenceStorage,
    InMemoryIncidentRepository,
    InMemoryLocalityRepository,
    InMemoryNotificationPublisher,
    InMemoryReportRepository,
)
from .config import AppConfig
from .domain.errors import (
    IncidentNotFoundError,
    InvalidInputError,
    LocalityNotFoundError,
)
from .domain.models import IncidentCategory, OperationalSeverity
from .schemas.evidence import PresignEvidenceRequest, PresignEvidenceResponse
from .schemas.incident import (
    DetectIncidentRequest,
    IncidentDetailResponse,
    IncidentHistoryResponse,
    IncidentResponse,
    LocalityResponse,
    UpdateIncidentStatusRequest,
)
from .schemas.report import CreateReportRequest, ReportResponse
from .services.evidence_service import EvidenceService
from .services.incident_detection_service import IncidentDetectionService
from .services.incident_service import IncidentService
from .services.report_service import ReportService


def create_app(config: AppConfig | None = None) -> FastAPI:
    """Create a FastAPI app wired to in-memory repositories for local development."""
    cfg = config or AppConfig.from_env()

    localities = InMemoryLocalityRepository()
    reports = InMemoryReportRepository()
    incidents = InMemoryIncidentRepository()
    notifier = InMemoryNotificationPublisher()
    evidence_storage = InMemoryEvidenceStorage(
        bucket_name=cfg.evidence_bucket or "nadhinazar-local-evidence",
        ttl_seconds=cfg.presign_ttl_seconds,
    )

    detector = IncidentDetectionService(
        config=cfg,
        locality_repo=localities,
        report_repo=reports,
        incident_repo=incidents,
        notifier=notifier,
    )
    report_service = ReportService(
        config=cfg,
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
        config=cfg,
        locality_repo=localities,
        evidence_storage=evidence_storage,
    )
    demo_seed_response: dict[str, object] | None = None

    app = FastAPI(
        title="NadhiNazar Local API",
        version="0.1.0",
        description="Local FastAPI development server backed by in-memory repositories (no AWS resources connected).",
    )

    allowed_origins = {
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    }
    if cfg.cors_allowed_origin and cfg.cors_allowed_origin != "*":
        allowed_origins.add(cfg.cors_allowed_origin)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Api-Key"],
    )

    @app.exception_handler(LocalityNotFoundError)
    @app.exception_handler(IncidentNotFoundError)
    async def handle_not_found(_request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"error": "not_found", "message": str(exc)},
        )

    @app.exception_handler(InvalidInputError)
    async def handle_invalid_input(
        _request: Request, exc: InvalidInputError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={"error": "invalid_input", "message": str(exc)},
        )

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "nadhinazar-local-api",
            "environment": cfg.environment,
            "storage_mode": "in_memory",
        }

    @app.get("/api/v1/localities")
    def list_localities() -> dict[str, object]:
        items = [
            LocalityResponse.from_domain(loc).model_dump(mode="json")
            for loc in incident_service.list_localities()
        ]
        return {"items": items, "count": len(items)}

    @app.post("/api/v1/evidence/presign", response_model=PresignEvidenceResponse)
    def presign_evidence(
        payload: PresignEvidenceRequest, request: Request
    ) -> PresignEvidenceResponse:
        response = evidence_service.create_presigned_upload(payload)
        if isinstance(evidence_storage, InMemoryEvidenceStorage):
            response = response.model_copy(
                update={
                    "upload_url": (
                        f"{str(request.base_url).rstrip('/')}/api/v1/evidence/upload"
                        f"?key={quote(response.s3_key, safe='')}"
                    )
                }
            )
        return response

    @app.put("/api/v1/evidence/upload")
    async def upload_local_evidence(
        request: Request, key: str = Query(..., min_length=10, max_length=256)
    ) -> dict[str, str]:
        if not isinstance(evidence_storage, InMemoryEvidenceStorage):
            raise InvalidInputError("Local evidence upload is not enabled.")
        if not key.startswith("evidence/") or ".." in key:
            raise InvalidInputError("Invalid evidence key.")
        content = await request.body()
        if len(content) > cfg.max_evidence_bytes:
            raise InvalidInputError(
                f"Evidence file exceeds max allowed size ({cfg.max_evidence_bytes} bytes)."
            )
        evidence_storage.save_upload(key, content)
        return {"s3_key": key, "status": "uploaded"}

    @app.post("/api/v1/reports")
    def create_report(payload: CreateReportRequest) -> JSONResponse:
        result = report_service.submit_report(payload)
        status_code = 200 if result.duplicate_suppressed else 201
        body = {
            "report": ReportResponse.from_domain(result.report).model_dump(mode="json"),
            "duplicate_suppressed": result.duplicate_suppressed,
            "incident": (
                IncidentResponse.from_domain(result.incident).model_dump(mode="json")
                if result.incident
                else None
            ),
            "notification_dispatched": result.notification_dispatched,
        }
        return JSONResponse(status_code=status_code, content=body)

    @app.post("/api/v1/demo/seed")
    def seed_demo_scenario() -> dict[str, object]:
        """Seed one clearly labelled three-resident demo cluster in local/dev mode."""
        nonlocal demo_seed_response
        if cfg.environment not in {"dev", "demo", "hackathon"}:
            raise InvalidInputError("Demo seeding is disabled outside local/dev environments.")
        if demo_seed_response is not None:
            return demo_seed_response
        responses = []
        for index in range(1, 4):
            result = report_service.submit_report(
                CreateReportRequest(
                    locality_id="WARD-172#GANDHI-NAGAR-3M",
                    category=IncidentCategory.TURBIDITY,
                    summary=f"Demo report {index}: cloudy sediment noticed during morning supply.",
                    resident_token=f"demo-gandhi-nagar-resident-{index}",
                )
            )
            responses.append(
                {
                    "report_id": result.report.report_id,
                    "incident_id": result.incident.incident_id if result.incident else None,
                }
            )
        demo_seed_response = {
            "reports": responses,
            "message": "Seeded three distinct demo residents.",
        }
        return demo_seed_response

    @app.get("/api/v1/reports")
    def list_reports(
        locality_id: str = Query(..., min_length=3),
        category: IncidentCategory | None = Query(default=None),
        since_minutes: int = Query(default=120, ge=1, le=1440),
        limit: int = Query(default=25, ge=1, le=100),
    ) -> dict[str, object]:
        items = [
            ReportResponse.from_domain(rep).model_dump(mode="json")
            for rep in report_service.list_reports(
                locality_id=locality_id,
                category=category,
                since_minutes=since_minutes,
                limit=limit,
            )
        ]
        return {"items": items, "count": len(items)}

    @app.post("/api/v1/incidents/detect")
    def detect_incidents(payload: DetectIncidentRequest) -> dict[str, object]:
        result = detector.detect_for_locality(
            locality_id=payload.locality_id,
            category=payload.category,
            as_of=payload.as_of,
        )
        return {
            "incident": IncidentResponse.from_domain(result.incident).model_dump(
                mode="json"
            ),
            "transition": result.transition,
            "evaluated_reports": result.evaluated_reports,
            "notification_dispatched": result.notification_dispatched,
        }

    @app.get("/api/v1/incidents")
    def list_incidents(
        severity: str | None = Query(default=None),
        locality_id: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=100),
    ) -> dict[str, object]:
        parsed_severity: OperationalSeverity | None = None
        if severity and severity != "all":
            try:
                parsed_severity = OperationalSeverity(severity)
            except ValueError as exc:
                raise InvalidInputError(f"Invalid severity '{severity}'.") from exc

        items = [
            IncidentResponse.from_domain(inc).model_dump(mode="json")
            for inc in incident_service.list_incidents(
                severity=parsed_severity,
                locality_id=locality_id,
                limit=limit,
            )
        ]
        return {"items": items, "count": len(items)}

    @app.get("/api/v1/incidents/{incident_id}", response_model=IncidentDetailResponse)
    def get_incident_detail(incident_id: str) -> IncidentDetailResponse:
        incident, history = incident_service.get_incident_detail(incident_id)
        return IncidentDetailResponse(
            incident=IncidentResponse.from_domain(incident),
            history=[IncidentHistoryResponse.from_domain(h) for h in history],
        )

    @app.patch("/api/v1/incidents/{incident_id}/status")
    def update_incident_status(
        incident_id: str,
        payload: UpdateIncidentStatusRequest,
    ) -> dict[str, object]:
        incident, entry, notified = incident_service.update_status(incident_id, payload)
        return {
            "incident": IncidentResponse.from_domain(incident).model_dump(mode="json"),
            "history_entry": IncidentHistoryResponse.from_domain(entry).model_dump(
                mode="json"
            ),
            "notification_dispatched": notified,
        }

    return app


app = create_app()
