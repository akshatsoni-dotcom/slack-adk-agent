#!/usr/bin/env bash
# Deletes the Cloud Run service entirely.
source "$(dirname "$0")/_common.sh"
gcloud run services delete "$SERVICE_NAME" --project "$PROJECT_ID" --region "$REGION" --quiet
echo "🗑️  $SERVICE_NAME deleted. Redeploy any time with ./scripts/deploy.sh"
