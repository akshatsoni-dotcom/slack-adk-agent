#!/usr/bin/env bash
# Shows the service's most recent logs (needs the Logs Viewer role).
source "$(dirname "$0")/_common.sh"
gcloud run services logs read "$SERVICE_NAME" --project "$PROJECT_ID" --region "$REGION" --limit "${1:-100}"
