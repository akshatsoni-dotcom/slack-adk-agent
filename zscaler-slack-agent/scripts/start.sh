#!/usr/bin/env bash
# Brings the bot back online after stop.sh.
source "$(dirname "$0")/_common.sh"
gcloud run services update "$SERVICE_NAME" --project "$PROJECT_ID" --region "$REGION" \
  --min-instances 1 --max-instances 1 --no-cpu-throttling --quiet
echo "▶️  $SERVICE_NAME is running. Test it in Slack."
