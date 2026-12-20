#!/usr/bin/env bash
set -euo pipefail

environment_name="${1:-hackathon}"
region="${AWS_REGION:-ap-south-1}"
stack_name="nadhinazar-frontend-${environment_name}"
repo_root="$(cd "$(dirname "$0")/.." && pwd)"

aws cloudformation deploy \
  --template-file "$repo_root/frontend/template.yaml" \
  --stack-name "$stack_name" \
  --parameter-overrides "EnvironmentName=${environment_name}" \
  --region "$region"

aws cloudformation describe-stacks \
  --stack-name "$stack_name" \
  --region "$region" \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendUrl'].OutputValue | [0]" \
  --output text
