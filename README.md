# NadhiNazar

NadhiNazar is a community-based water-supply early-warning and incident coordination platform. Residents report observations, the backend correlates nearby reports, and the radar presents potential incidents with explicit severity and verification status.

> NadhiNazar is not a certified water-quality testing system. Community observations do not prove that water is contaminated or safe. Verification requires an official or laboratory check.

## Current status

- React + TypeScript + Vite + Tailwind frontend
- FastAPI local API backed by in-memory repositories
- AWS Lambda handlers and DynamoDB/SNS/S3 adapters prepared
- Deterministic same-category and related-pattern detection
- Duplicate suppression using salted resident-token hashes
- Incident history, severity and verification-status display
- Resident report centre, current-feed insights, and clearly simulated Authority Connect workflow
- Cognito staff groups prepared for steward and authority incident-status updates
- No AWS resources are deployed by this repository automatically

## Local development

### Frontend

```bash
npm install
npm run dev
```

Without `VITE_API_BASE_URL`, the frontend uses clearly labelled simulated data. To connect to the local API:

```bash
VITE_API_BASE_URL=http://127.0.0.1:8000 npm run dev
```

Production build:

```bash
npm run build
```

When running Vite in development with the local API, the radar includes a
**Load 3-report demo** action. It creates three distinct demo residents in the
seeded Gandhi Nagar locality and demonstrates the deterministic Watch →
Advisory transition. The local fake-seed endpoint is not part of the deployed
Lambda routes. The report form supports optional JPEG, PNG, or WebP evidence
uploads through the presigned-upload contract; local uploads are held in API
process memory, while deployed uploads require explicitly enabled private S3.

### Backend

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/uvicorn nadhinazar.local_api:app --reload --port 8000
```

Run tests from the repository root:

```bash
backend/.venv/bin/python -m pytest -c backend/pyproject.toml -v
```

Seed the canonical locality catalog after creating an approved DynamoDB stack:

```bash
cd backend
PYTHONPATH=src .venv/bin/python scripts/seed_localities.py \
  --table-name nadhinazar-localities-hackathon
```

The seed command is idempotent and writes only the locality metadata used by
the report form and public schematic map. Verify the AWS account and region
before running it.

The local API uses in-memory storage and never connects to AWS.

## Environment variables

### Frontend

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | API base URL, for example `http://127.0.0.1:8000` or the deployed API Gateway `/v1` URL |

### Backend/SAM

The SAM template injects the table, bucket, topic, CORS, detection-threshold, and resident-hash-salt variables. Never put AWS credentials or the resident hash salt in frontend code.

## Architecture

See [docs/architecture.md](./docs/architecture.md) and the detailed [AWS architecture plan](./docs/aws-architecture-plan.md).

```text
React/Vite
    │ HTTPS + JSON
API Gateway
    │
Lambda handlers ─── Cognito authorizer for staff status updates
    │
Domain/services
    ├── DynamoDB: localities, reports, incidents, incident history
    ├── SNS: escalation/resolution notifications
    ├── S3: private optional evidence via presigned PUT
    └── CloudWatch: logs, retention and alarms
```

## Demo scenario

1. Start the local API and frontend.
2. Submit three clearly labelled simulated household reports for one locality.
3. Show the incident moving from Watch to Advisory while verification remains Suspected.
4. Open the incident detail history and explain the deterministic detection reasons.
5. Show the radar summary and Authority Connect draft.
6. Advance the Authority Connect status only as a simulated demo state; do not claim that an authority received it.

## AWS deployment safety

The AWS template is preparation for an operator-approved deployment. Its default free-tier profile uses pay-per-request DynamoDB, 7-day CloudWatch retention, scoped CORS, Lambda environment variables, and Cognito staff groups. Optional S3 evidence storage is disabled by default and must be explicitly enabled.

Before deployment:

1. Install and authenticate the AWS CLI and AWS SAM CLI.
2. Confirm the target AWS account and region (`ap-south-1` by default).
3. Replace the development CORS origin and set a strong `ResidentHashSalt` through a secure deployment mechanism.
4. Keep `EnableEvidenceStorage=false` and `AlertNotificationEmail` empty for the minimal free-tier profile unless you explicitly approve those optional services.
5. Run `sam validate` and `sam build` from `backend/`.
6. Review the change set produced by `sam deploy --guided`.
7. Obtain explicit operator approval immediately before creating resources.

No deployment command is run by the application or test suite.

See [docs/production-checklist.md](./docs/production-checklist.md) for the
operator-approved deployment, identity, civic-data, authority-integration, and
release checklist.

## Cost considerations

The design aims for low hackathon usage: DynamoDB on-demand, Lambda per-invocation billing, API Gateway requests, S3 storage/requests, SNS delivery, Cognito monthly active users, CloudWatch logs, and optional CloudFront/S3 frontend hosting. Charges depend on account region, traffic, retention, data transfer, and notification delivery. Delete the stack and evidence objects after the hackathon if they are no longer needed.

## Testing

The backend suite covers domain detection, duplicate suppression, local FastAPI integration, Lambda handlers, edge cases, DynamoDB serialization, SNS/S3 adapters, and Cognito staff-group authorization. The frontend is validated with TypeScript and the Vite production build.
