#!/usr/bin/env bash
# Builds the container from source (Cloud Build) and deploys it to Cloud Run.
#
#   ./scripts/deploy.sh                       # deploy with Agents CLI (default)
#   DEPLOY_WITH=gcloud ./scripts/deploy.sh    # fallback: plain gcloud, same result
#   ./scripts/deploy.sh --dry-run             # Agents CLI only: print the command, deploy nothing
#
# Both paths run `gcloud run deploy --source .` with the same settings, and both
# build this repo's Dockerfile (the Slack worker).
source "$(dirname "$0")/_common.sh"

for v in SLACK_BOT_TOKEN SLACK_APP_TOKEN; do
  if [[ -z "${!v:-}" || "${!v}" == *your-* ]]; then echo "❌ Set $v in .env"; exit 1; fi
done

DEPLOY_WITH="${DEPLOY_WITH:-agents-cli}"
if [[ "$DEPLOY_WITH" == "agents-cli" ]] && ! command -v agents-cli >/dev/null; then
  echo "⚠️  agents-cli not found, falling back to gcloud (install: uv tool install google-agents-cli)"
  DEPLOY_WITH=gcloud
fi

echo "🚀 Deploying $SERVICE_NAME to Cloud Run ($PROJECT_ID, $REGION) as $RUNTIME_SA via $DEPLOY_WITH"

# Why these settings (same on both paths):
#   service account            run as the least-privilege workshop identity
#   no unauthenticated access  Socket Mode is outbound-only, nobody needs to call in
#   min/max instances 1        one always-on instance holds the Slack WebSocket;
#                              only one, because sessions live in its memory
#   no CPU throttling          keep CPU on between requests (instance-based
#                              billing), so the socket and agent runs keep working
#   1Gi memory                 plenty for this agent (Agents CLI default is 4Gi)

if [[ "$DEPLOY_WITH" == "agents-cli" ]]; then
  # Agents CLI copies every value in .env into the service's env vars (Slack
  # tokens included) and prints them as ***. --update-env-vars wins over .env.
  # Always pass the sizing flags: if they're omitted, a first deploy gets the
  # Agents CLI defaults (4Gi, up to 10 instances).
  agents-cli deploy \
    --project "$PROJECT_ID" \
    --region "$REGION" \
    --service-name "$SERVICE_NAME" \
    --service-account "$RUNTIME_SA" \
    --min-instances 1 \
    --max-instances 1 \
    --cpu 1 \
    --memory 1Gi \
    --update-env-vars "GOOGLE_GENAI_USE_VERTEXAI=true,GOOGLE_CLOUD_PROJECT=${PROJECT_ID},GOOGLE_CLOUD_LOCATION=${GOOGLE_CLOUD_LOCATION:-global}" \
    --no-confirm-project \
    "$@"
else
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
fi

[[ " $* " == *" --dry-run "* ]] && exit 0
echo "🎉 Deployed. Mention @your-app in Slack to test. Logs: ./scripts/logs.sh  Pause: ./scripts/stop.sh"
