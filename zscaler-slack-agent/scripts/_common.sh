#!/usr/bin/env bash
# Shared settings for the deploy/start/stop/delete/logs scripts.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  echo "❌ .env not found. Run: cp .env.example .env  (then fill it in)"; exit 1
fi
set -a; source .env; set +a

PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${REGION:-us-central1}"
WORKSHOP_NAME="${WORKSHOP_NAME:-}"
if [[ -z "$PROJECT_ID" ]]; then echo "❌ Set GOOGLE_CLOUD_PROJECT in .env"; exit 1; fi
if [[ -z "$WORKSHOP_NAME" || "$WORKSHOP_NAME" == "yourname" ]]; then
  echo "❌ Set WORKSHOP_NAME in .env (e.g. jdoe) so your service name is unique"; exit 1
fi

# Cloud Run service names: lowercase letters, digits and hyphens.
SERVICE_NAME="tech-scout-$(echo "$WORKSHOP_NAME" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9-\n' '-')"
RUNTIME_SA="${RUNTIME_SA:-adk-workshop-runtime@${PROJECT_ID}.iam.gserviceaccount.com}"
