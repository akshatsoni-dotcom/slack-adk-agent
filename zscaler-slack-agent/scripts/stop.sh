#!/usr/bin/env bash
# Scales to zero: the bot goes offline and stops costing compute.
source "$(dirname "$0")/_common.sh"
gcloud run services update "$SERVICE_NAME" --project "$PROJECT_ID" --region "$REGION" \
  --min-instances 0 --max-instances 1 --cpu-throttling --quiet
echo "⏸️  $SERVICE_NAME scaled to zero. Run ./scripts/start.sh before a demo."
