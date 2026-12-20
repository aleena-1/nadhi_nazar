# NadhiNazar architecture

## Safety boundaries

NadhiNazar aggregates community observations into operational signals. It does not diagnose contamination, certify safety, or replace laboratory/utility verification. Public views use locality and approximate distribution-zone labels; household addresses are never returned.

## Runtime layers

### Frontend

The React/Vite application keeps the current visual identity and supports two modes:

- **Preview mode:** `VITE_API_BASE_URL` is unset; simulated records are labelled and stay local to the browser.
- **API mode:** `VITE_API_BASE_URL` is set; localities, incidents, incident detail/history, and report submission use the existing REST contracts.

The resident report centre stores a browser-local history of the current session. A future authenticated resident history endpoint must filter by a server-side resident identity hash and must never expose another resident's reports.

### API and services

The local FastAPI app and direct Lambda handlers share Pydantic schemas and application services. The detector groups reports by locality, time window, and category pattern family, deduplicates by salted resident hash, and escalates Watch → Advisory → Alert only when distinct corroborations reach configured thresholds.

Automatic detection always leaves verification as `suspected`. Only a steward/authority workflow can change verification status, and deployed status mutation is protected by the Cognito staff authorizer and group claim guard.

### Storage and notifications

- DynamoDB stores localities, reports, incidents, and immutable incident history.
- S3 stores optional evidence privately through short-lived presigned uploads.
- SNS publishes escalation, verification, and resolution events.
- CloudWatch receives structured logs and configured error alarms.

## Authentication model

Residents remain anonymous and use privacy-safe browser tokens for duplicate suppression. Staff authentication is prepared with an Amazon Cognito user pool and `steward` / `authority` groups. API Gateway protects incident status updates, and the Lambda handler checks the group claim when API Gateway supplies an authorizer context.

This is intentionally not a claim that users have been provisioned. User creation, group assignment, and frontend sign-in configuration require operator-controlled deployment steps.

## Authority Connect boundary

The frontend includes a clearly labelled simulated complaint workflow with Draft → Submitted → Acknowledged → Under investigation → Resolved states. It does not send a complaint, invent authority contact details, or imply acknowledgement. A production connector requires a verified directory entry, a documented external submission mechanism, and an audit trail for the external reference ID.

## Geographic map boundary

The current schematic is explicitly illustrative and uses normalized display coordinates. A true OpenStreetMap/Leaflet view requires approved locality latitude/longitude or boundary data. The application must not infer or invent those coordinates from household reports. Once verified locality geometry is supplied, it can be added as a separate map layer while retaining approximate public markers.

## Deployment shape

The backend SAM template provisions API Gateway, Lambda, DynamoDB, SNS, Cognito staff authentication, and CloudWatch resources. Optional private S3 evidence storage is disabled by default for the free-tier profile. Frontend hosting on S3/CloudFront should be deployed separately only if approved after the API URL is known.

Deployment is intentionally not automatic. Validate and review the CloudFormation change set, then obtain explicit approval before `sam deploy`.
