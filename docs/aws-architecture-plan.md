# NadhiNazar — AWS Serverless Backend Architecture & Implementation Plan

> **Status:** Architecture & Implementation Plan (AWS deployment not executed)  
> **Current State:** React/Vite frontend supports preview mode and the configured local API. FastAPI/Lambda handlers, DynamoDB/SNS/S3 adapters, Cognito staff authorization preparation, and SAM infrastructure are present. **No AWS resources have been provisioned by this project.**

---

## 1. Frontend Alignment Summary

Inspected files in `src/`:
- `src/types/signal.ts` defines `WaterSignal`, `IncidentCategory` (`turbidity`, `pressure-drop`, `contamination-odor`, `supply-outage`, `pipeline-leak`), and `SignalSeverity` (`watch`, `advisory`, `alert`, `resolved`).
- `src/features/home/TestSignalModal.tsx` captures `wardName`, `neighbourhood`, `category`, and `summary` (ready to extend with `localityId` and optional photo upload via S3 pre-signed URL).
- `src/features/home/SignalRadarSection.tsx` and `HeroSection.tsx` render aggregated ward clusters (`corroborations`, `confidencePct`, `severity`, `timeWindow`, `coordinatesLabel`, `mapX`, `mapY`).

Separating **individual resident reports** (write-heavy inputs) from **aggregated neighbourhood incidents** (read-heavy radar outputs) ensures the backend maps cleanly to the existing UI without rewriting the frontend design.

---

## 2. Backend Architecture & Framework Recommendation

### Layered Python 3.12 Architecture (FastAPI-Compatible)

```text
backend/
├── src/nadhinazar/
│   ├── domain/                  # Pure Python models & deterministic detection engine (no AWS/HTTP deps)
│   │   ├── models.py
│   │   └── detector.py
│   ├── schemas/                 # Pydantic v2 request/response DTOs (shared by Lambda & FastAPI)
│   │   ├── report.py
│   │   ├── incident.py
│   │   └── evidence.py
│   ├── services/                # Application use-cases (create_report, detect_incident, update_status)
│   │   ├── report_service.py
│   │   ├── incident_service.py
│   │   └── evidence_service.py
│   ├── adapters/                # Concrete AWS boto3 & in-memory repositories
│   │   ├── dynamodb_repo.py
│   │   ├── sns_notifier.py
│   │   ├── s3_evidence.py
│   │   └── memory_repo.py       # Local unit/hackathon testing without AWS
│   ├── handlers/                # Direct AWS Lambda entrypoints (recommended for SAM deployment)
│   │   ├── reports.py
│   │   ├── incidents.py
│   │   ├── evidence.py
│   │   └── health.py
│   └── local_api.py             # Optional FastAPI app for local `uvicorn` + OpenAPI `/docs`
└── tests/
    ├── unit/                    # Deterministic detector & schema tests
    └── integration/             # API contract tests via FastAPI TestClient
```

### Recommendation: Direct Lambda Handlers vs. FastAPI on Lambda (`Mangum`)

| Criterion | Direct Lambda Handlers + Shared Pydantic Services **(Recommended)** | FastAPI + `Mangum` in a Single Lambda |
| :--- | :--- | :--- |
| **IAM Least Privilege** | Per-function IAM policies (e.g., `evidence` Lambda only has `s3:PutObject`, `incidents` read Lambda has read-only DynamoDB) | Single Lambda accumulates combined S3 + DynamoDB + SNS permissions |
| **Cold Start & Bundle** | Minimal dependencies (`pydantic`, `boto3` provided in runtime) | Larger zip + ASGI translation overhead on every cold start |
| **CloudWatch Observability** | Dedicated CloudWatch log groups, error metrics, and alarms per capability | All routes share one log stream unless manually segmented |
| **Async / Event Triggers** | Same `services/` layer works seamlessly for DynamoDB Streams or EventBridge | `Mangum` only handles HTTP API Gateway events |
| **FastAPI Compatibility** | `schemas/` and `services/` use Pydantic v2 and type hints, plus `local_api.py` gives local Swagger `/docs` | Native FastAPI routing in both local dev and AWS |

**Recommendation:** Use **Direct Lambda Handlers** in AWS SAM backed by **FastAPI-compatible Pydantic v2 schemas and pure Python services**, while keeping `local_api.py` (FastAPI) for local development and Swagger documentation.

---

## 3. DynamoDB Data Model

All table names are injected via environment variables (`LOCALITIES_TABLE`, `REPORTS_TABLE`, `INCIDENTS_TABLE`, `INCIDENT_HISTORY_TABLE`). All tables use `BillingMode: PAY_PER_REQUEST` (no idle provisioned capacity charges).

### Table 1: `NadhiNazarLocalities`
Stores ward/block metadata and schematic map coordinates (`mapX`, `mapY`) for consistent frontend rendering.
- **PK:** `locality_id` (String, e.g., `WARD-172#GANDHI-NAGAR-3M`)
- **Attributes:** `ward_id`, `ward_name`, `neighbourhood`, `coordinates_label`, `map_x` (Number), `map_y` (Number), `sns_topic_arn` (optional override), `active` (Boolean)

### Table 2: `NadhiNazarReports`
Stores individual resident observations (no personal names, phone numbers, or house numbers).
- **PK:** `locality_id` (String)
- **SK:** `observed_at#report_id` (String, ISO-8601 UTC timestamp + ULID/UUID for chronological range queries)
- **Attributes:**
  - `report_id` (String)
  - `category` (String: `turbidity | pressure-drop | contamination-odor | supply-outage | pipeline-leak`)
  - `summary` (String, max 500 chars)
  - `reporter_token_hash` (String, SHA-256 salted session/device hash for spam/duplicate suppression)
  - `photo_s3_key` (String, optional)
  - `incident_id` (String, nullable until linked)
  - `ttl_epoch` (Number, optional retention attribute)
- **GSI-1 (`ReportByIdIndex`):** `PK: report_id` (for direct `GET /api/v1/reports/{report_id}`)

### Table 3: `NadhiNazarIncidents`
Stores aggregated neighbourhood incidents mapped directly to the frontend `WaterSignal` shape.
- **PK:** `incident_id` (String, e.g., `NN-20261218-001`)
- **Attributes:** `locality_id`, `ward_name`, `neighbourhood`, `coordinates_label`, `map_x`, `map_y`, `category`, `category_label`, `severity` (`watch | advisory | alert | resolved`), `summary`, `corroborations` (Number), `confidence_pct` (Number), `window_start`, `last_report_at`, `updated_at`, `last_notified_severity`
- **GSI-1 (`BySeverityUpdatedIndex`):** `PK: severity`, `SK: updated_at` (powers filtered `GET /api/v1/incidents?severity=alert` via `Query`, avoiding `Scan`)
- **GSI-2 (`ByLocalityCategoryWindowIndex`):** `PK: locality_id#category`, `SK: last_report_at` (powers deterministic lookup of open incidents during detection)

### Table 4: `NadhiNazarIncidentHistory`
Immutable audit trail for incident escalations and steward resolutions.
- **PK:** `incident_id` (String)
- **SK:** `changed_at#event_id` (String)
- **Attributes:** `previous_severity`, `new_severity`, `corroborations`, `confidence_pct`, `reason`, `actor_type` (`system_detector | ward_steward`)

---

## 4. REST API Contracts (Amazon API Gateway)

Base URL configured in frontend via `VITE_API_BASE_URL` (e.g., `https://<api-id>.execute-api.<region>.amazonaws.com/v1`). No AWS credentials or IAM secrets in frontend code.

### 4.1 `GET /api/v1/health`
- **Response `200`:** `{ "status": "ok", "service": "nadhinazar-api", "environment": "dev" }`

### 4.2 `GET /api/v1/localities`
- **Response `200`:** `{ "items": [ { "localityId": "...", "wardName": "...", "neighbourhood": "...", "coordinatesLabel": "...", "mapX": 64, "mapY": 36 } ] }`

### 4.3 `POST /api/v1/evidence/presign`
Generates a short-lived S3 `PUT` pre-signed URL (`ExpiresIn=300` seconds) for optional photo evidence.
- **Request:** `{ "localityId": "WARD-172#GANDHI-NAGAR-3M", "contentType": "image/jpeg", "sizeBytes": 420000 }`
- **Validation:** Only `image/jpeg`, `image/png`, `image/webp`; max `5 MB` (`5242880` bytes).
- **Response `200`:** `{ "uploadUrl": "https://...", "s3Key": "evidence/WARD-172/...", "expiresInSeconds": 300 }`

### 4.4 `POST /api/v1/reports`
Creates a resident report and triggers deterministic incident detection.
- **Request:**
  ```json
  {
    "localityId": "WARD-172#GANDHI-NAGAR-3M",
    "category": "turbidity",
    "summary": "Sudden brownish sediment during morning supply.",
    "photoS3Key": "evidence/WARD-172/abc123.jpg",
    "clientSessionToken": "anon-session-hash-or-uuid"
  }
  ```
- **Response `201`:**
  ```json
  {
    "report": { "reportId": "REP-...", "localityId": "...", "category": "turbidity", "observedAt": "2026-12-18T13:20:00Z" },
    "incident": {
      "id": "NN-20261218-0001",
      "wardName": "Ward 172 · Adyar Basin",
      "neighbourhood": "Gandhi Nagar 3rd Main",
      "category": "turbidity",
      "categoryLabel": "Silt & Turbidity Spike",
      "severity": "advisory",
      "summary": "...",
      "corroborations": 3,
      "updatedAgo": "Just now",
      "timeWindow": "12:35 – 13:20 UTC",
      "coordinatesLabel": "Zone South-B · Main Feeder 4",
      "mapX": 64,
      "mapY": 36,
      "confidencePct": 78
    },
    "notificationDispatched": true
  }
  ```

### 4.5 `GET /api/v1/reports`
- **Query params:** `localityId` (required), `category` (optional), `sinceMinutes` (default `120`), `limit` (default `25`, max `100`).
- **Response `200`:** `{ "items": [ ... ], "count": 4 }` (never returns `reporter_token_hash`).

### 4.6 `POST /api/v1/incidents/detect`
Explicitly runs or re-evaluates deterministic clustering for a `(localityId, category, asOf)` tuple (useful for scheduled sweeps, replay tests, and admin verification).
- **Request:** `{ "localityId": "...", "category": "turbidity", "asOf": "2026-12-18T13:20:00Z" }`
- **Response `200`:** `{ "incident": { ... }, "evaluatedReports": 5, "uniqueCorroborations": 4, "transition": "watch -> advisory" }`

### 4.7 `GET /api/v1/incidents` & `GET /api/v1/incidents/{incidentId}`
- **Query params on list:** `severity` (`all | watch | advisory | alert | resolved`, default `all`), `localityId` (optional), `limit` (default `50`).
- **Response `200` (list):** `{ "items": [ /* WaterSignal[] */ ], "count": 4 }`
- **Response `200` (detail):** `{ "incident": { /* WaterSignal */ }, "history": [ /* IncidentHistory[] */ ] }`

### 4.8 `PATCH /api/v1/incidents/{incidentId}/status`
Updates incident status (e.g., ward steward marks `resolved` or escalates/confirms `alert`).
- **Request:** `{ "severity": "resolved", "reason": "Bypass valve isolated and water clear.", "actorLabel": "Ward Volunteer" }`
- **Auth note:** Protected in Phase 2 via API key / Cognito JWT authorizer on API Gateway (public residents cannot mark incidents resolved).
- **Response `200`:** Updated `WaterSignal` + appended `IncidentHistory` entry.

---

## 5. Deterministic Neighbourhood Incident Detection Algorithm

All thresholds are configurable via Lambda environment variables:
- `DETECTION_WINDOW_MINUTES` (default `60`)
- `ADVISORY_MIN_CORROBORATIONS` (default `3`)
- `ALERT_MIN_CORROBORATIONS` (default `5`)
- `PHOTO_CONFIDENCE_BONUS` (default `10`)

### Algorithm Steps (`detect_incident(locality_id, category, observed_at)`)

1. **Window Extraction:** Query `NadhiNazarReports` where `PK = locality_id` and `SK >= observed_at - DETECTION_WINDOW_MINUTES`, filtering to `category == target_category`.
2. **Duplicate / Spam Suppression:** Deduplicate by `reporter_token_hash` within the active window (keep earliest/latest unique reporter key, plus track `has_photo_evidence = any(r.photo_s3_key)`). Let `N = count(unique_reporters)`.
3. **Deterministic Severity Classification:**
   - `N >= ALERT_MIN_CORROBORATIONS` (`>= 5`) -> `severity = "alert"`
   - `N >= ADVISORY_MIN_CORROBORATIONS` (`3..4`) -> `severity = "advisory"`
   - `N >= 1` (`1..2`) -> `severity = "watch"`
4. **Deterministic Confidence Formula (bounded `[35, 98]`):**
   - Base score by `N`: `min(88, 35 + (N - 1) * 14)` (e.g., `N=1 -> 35`, `N=2 -> 49`, `N=3 -> 63`, `N=4 -> 77`, `N=5 -> 88`)
   - Photo bonus: `+10` if `has_photo_evidence` is true
   - `confidence_pct = min(98, base_score + photo_bonus)`
5. **Incident Cluster Resolution:**
   - Query `NadhiNazarIncidents` `GSI-2` (`PK = locality_id#category`) for the most recent open incident (`severity != "resolved"`) with `last_report_at >= observed_at - DETECTION_WINDOW_MINUTES`.
   - If found: escalate monotonically (`severity_rank(new) >= severity_rank(current)`), update `corroborations = N`, `confidence_pct`, `last_report_at`, and `updated_at`.
   - If not found: create a new incident record in `watch` / `advisory` / `alert`.
6. **History & SNS Escalation Gate:**
   - Whenever `new_severity != previous_severity` (or on initial creation): append an immutable record to `NadhiNazarIncidentHistory`.
   - Publish an Amazon SNS message **only when escalating to `advisory` or `alert` (and `last_notified_severity != new_severity`)**, or when explicitly resolved—preventing duplicate alert storms when a 6th or 7th neighbor reports the same incident.

---

## 6. AWS SAM Deployment & Configurability Plan

### Tooling
- **AWS SAM CLI** (`template.yaml` + `samconfig.toml`) — free, open-source CloudFormation transform for serverless apps.
- Local testing before AWS deploy: `pytest` against `memory_repo.py` + `sam local start-api` (optional Docker local simulation).

### Parameterized `template.yaml` Resources
- **Parameters:** `EnvironmentName` (`dev` / `hackathon` / `prod`), `CorsAllowedOrigin`, `DetectionWindowMinutes`, `AdvisoryThreshold`, `AlertThreshold`, `LogRetentionDays` (`14`), `AlertNotificationEmail` (optional SNS email subscription).
- **API Gateway:** `AWS::Serverless::HttpApi` (or `RestApi`) with strict CORS (`AllowOrigins: [!Ref CorsAllowedOrigin]`) and usage throttling (`ThrottlingBurstLimit: 50`, `ThrottlingRateLimit: 25`).
- **Lambdas (Python 3.12):** `CreateReportFunction`, `ListReportsFunction`, `DetectIncidentsFunction`, `ListIncidentsFunction`, `GetIncidentDetailFunction`, `UpdateIncidentStatusFunction`, `PresignEvidenceFunction`, `HealthFunction`.
- **DynamoDB Tables:** 4 tables with `PAY_PER_REQUEST`, PITR disabled in `dev` to stay free-tier friendly (configurable parameter for `prod`).
- **S3 Evidence Bucket:** `PublicAccessBlockConfiguration` all `true`, server-side encryption `AES256`, strict CORS `PUT` only from `CorsAllowedOrigin`, `LifecycleConfiguration` expiring `evidence/` objects after `14` days in hackathon mode.
- **SNS Topic:** `NadhiNazarAlertsTopic` with Lambda publish permission only (`sns:Publish`) and structured JSON + SMS/Email-readable message attributes (`localityId`, `severity`, `category`).
- **CloudWatch:** Explicit `AWS::Logs::LogGroup` per Lambda with `RetentionInDays: !Ref LogRetentionDays`, structured JSON logging (`request_id`, `locality_id`, `incident_id`, `severity`, `duration_ms`), and an alarm on Lambda `Errors > 0`.

### Security & Frontend Integration Rules
1. **Zero credentials in frontend:** Frontend communicates solely with `VITE_API_BASE_URL` over HTTPS; photo uploads use short-lived S3 pre-signed `PUT` URLs.
2. **Graceful Preview Fallback:** When `VITE_API_BASE_URL` is unset, the frontend stays in its current `MOCK_SIGNALS` demo mode so local development never breaks.
3. **No premature provisioning:** AWS resources are only created when you explicitly run/approve `sam deploy --guided`.
