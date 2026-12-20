#!/usr/bin/env bash
set -euo pipefail

environment_name="${1:-hackathon}"
stack_name="nadhinazar-frontend-${environment_name}"
region="${AWS_REGION:-ap-south-1}"

if [[ -z "${VITE_API_BASE_URL:-}" ]]; then
  echo "Set VITE_API_BASE_URL to the deployed API base URL before publishing." >&2
  exit 2
fi

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_root"
VITE_API_BASE_URL="$VITE_API_BASE_URL" npm run build

bucket_name="$(aws cloudformation describe-stacks \
  --stack-name "$stack_name" \
  --region "$region" \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue | [0]" \
  --output text)"
distribution_id="$(aws cloudformation describe-stacks \
  --stack-name "$stack_name" \
  --region "$region" \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendDistributionId'].OutputValue | [0]" \
  --output text)"

aws s3 sync dist "s3://${bucket_name}" --delete --region "$region"
aws cloudfront create-invalidation \
  --distribution-id "$distribution_id" \
  --paths '/*' >/dev/null

echo "Published NadhiNazar frontend to the CloudFront distribution in ${region}."
