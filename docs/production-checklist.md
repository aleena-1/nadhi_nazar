# NadhiNazar production checklist

This checklist separates work that is implemented locally from work that requires operator credentials, approved civic data, or an external authority decision.

## Implemented in this repository

- Local FastAPI API with in-memory repositories
- Deterministic same-category and related-pattern detection
- Duplicate suppression using salted resident tokens
- Seeded locality catalog for the local/demo environment
- **Load 3-report demo** button for the Watch → Advisory walkthrough
- Optional JPEG/PNG/WebP photo evidence flow using presigned uploads
- Private local evidence-upload test path
- AWS SAM infrastructure definition for the deployable backend

## Priority 1 — operator-approved deployment

1. Install and authenticate the AWS CLI and SAM CLI.
2. Confirm the target AWS account and `ap-south-1` (or an explicitly approved region).
3. Replace the development `CorsAllowedOrigin`.
4. Provide a strong `ResidentHashSalt` through a secure deployment mechanism.
5. Keep `EnableEvidenceStorage=false` unless private evidence is approved.
6. Run `sam validate` and `sam build` from `backend/`.
7. Review the generated CloudFormation change set.
8. Run `sam deploy --guided` only after explicit operator approval.
9. Seed approved locality metadata into DynamoDB.
10. Set the frontend `VITE_API_BASE_URL` to the deployed API URL and build the frontend.

No AWS deployment is performed automatically by the application or test suite.

## Priority 2 — identity and operations

- Create Cognito staff users and assign `steward` / `authority` groups.
- Test that anonymous residents can submit reports but cannot update incident status.
- Configure CloudWatch retention, alarms, and an incident-response runbook.
- Decide retention/deletion rules for reports, hashes, incident history, and evidence.
- Configure SNS recipients only after alert wording and ownership are approved.

## Priority 3 — approved civic data and authority workflow

- Replace the illustrative locality catalog with approved ward/block records.
- Supply verified map geometry or coordinates; never infer household locations.
- Select the official authority directory and submission mechanism.
- Implement the external connector only after its endpoint, authentication, rate limits, privacy terms, and audit requirements are documented.
- Store the external reference ID and connector status in an auditable workflow.

Until those decisions are made, **Authority Connect remains deliberately simulated** and does not claim that a complaint was sent or acknowledged.

## Priority 4 — release quality

- Add deployed-infrastructure end-to-end tests.
- Test CORS, throttling, authentication failures, malformed input, duplicate reports, and evidence limits.
- Add CI/CD for frontend and backend builds.
- Host the frontend on an approved domain, such as S3/CloudFront.
- Complete a privacy/security review and a full demo using deployed services.
