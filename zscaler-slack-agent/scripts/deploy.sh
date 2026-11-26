#!/usr/bin/env bash
# Builds the container from source (Cloud Build) and deploys it to Cloud Run.
source "$(dirname "$0")/_common.sh"

for v in SLACK_BOT_TOKEN SLACK_APP_TOKEN; do
  if [[ -z "${!v:-}" || "${!v}" == *your-* ]]; then echo "❌ Set $v in .env"; exit 1; fi
done

# Env vars go in a temporary YAML file, so values with commas or special
# characters can't break the command line. It's deleted when the script exits.
ENV_FILE="$(mktemp)"; trap 'rm -f "$ENV_FILE"' EXIT
cat > "$ENV_FILE" <<YAML
GOOGLE_GENAI_USE_VERTEXAI: "true"
GOOGLE_CLOUD_PROJECT: "${PROJECT_ID}"
GOOGLE_CLOUD_LOCATION: "${GOOGLE_CLOUD_LOCATION:-global}"
SCOUT_MODEL: "${SCOUT_MODEL:-gemini-3.8-flash}"
SUBAGENT_THINKING_LEVEL: "${SUBAGENT_THINKING_LEVEL:-low}"
ENABLE_REPO_ANALYST: "${ENABLE_REPO_ANALYST:-true}"
SLACK_BOT_TOKEN: "${SLACK_BOT_TOKEN}"
SLACK_APP_TOKEN: "${SLACK_APP_TOKEN}"
YAML

echo "🚀 Deploying $SERVICE_NAME to Cloud Run ($PROJECT_ID, $REGION) as $RUNTIME_SA"

# Why these flags:
#   --service-account          run as the least-privilege workshop identity
#   --no-allow-unauthenticated no public access; Socket Mode is outbound-only
#   --min/max-instances 1      one always-on instance holds the Slack WebSocket;
#                              only one, because sessions live in its memory
#   --no-cpu-throttling        keep CPU on between requests (instance-based
#                              billing), so the socket and agent runs keep working
gcloud run deploy "$SERVICE_NAME" \
  --source . \
  --project "$PROJECT_ID" \
  --region "$REGION" \
  --service-account "$RUNTIME_SA" \
  --no-allow-unauthenticated \
  --min-instances 1 \
  --max-instances 1 \
  --no-cpu-throttling \
  --cpu 1 \
  --memory 1Gi \
  --env-vars-file "$ENV_FILE" \
  --labels "app=tech-scout,owner=${SERVICE_NAME#tech-scout-}" \
  --quiet

echo "🎉 Deployed. Mention @your-app in Slack to test. Logs: ./scripts/logs.sh  Pause: ./scripts/stop.sh"
