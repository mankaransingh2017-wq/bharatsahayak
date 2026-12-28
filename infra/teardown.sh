#!/usr/bin/env bash
# Safe teardown script for BharatSahayak on Google Cloud Run (asia-south1).
# Defaults to DRY-RUN so nothing is deleted accidentally.
#
# Usage:
#   bash infra/teardown.sh                                   # dry-run preview
#   bash infra/teardown.sh --yes                             # delete Cloud Run service + Artifact Registry images
#   bash infra/teardown.sh --yes --delete-secrets --delete-sa  # full cleanup including secrets & runtime SA
set -euo pipefail

PROJECT="${PROJECT:-gemini-sprints26hyd-1329}"
REGION="${REGION:-asia-south1}"
SERVICE="${SERVICE:-bharatsahayak}"
AR_REPO="${AR_REPO:-bharatsahayak}"
SOURCE_AR_REPO="${SOURCE_AR_REPO:-cloud-run-source-deploy}"
RUNTIME_SA_NAME="${RUNTIME_SA_NAME:-bharatsahayak-run}"
RUNTIME_SA="${RUNTIME_SA_NAME}@${PROJECT}.iam.gserviceaccount.com"

EXECUTE=false
DELETE_SECRETS=false
DELETE_SA=false

for arg in "$@"; do
  case "$arg" in
    --yes) EXECUTE=true ;;
    --delete-secrets) DELETE_SECRETS=true ;;
    --delete-sa) DELETE_SA=true ;;
    -h|--help)
      sed -n '2,9p' "$0"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

run() {
  if [ "$EXECUTE" = true ]; then
    echo "+ $*"
    "$@"
  else
    echo "[DRY-RUN] $*"
  fi
}

echo "Target project: $PROJECT | Region: $REGION | Service: $SERVICE"
if [ "$EXECUTE" = false ]; then
  echo "Mode: DRY-RUN (pass --yes to execute deletions)"
fi

# 1. Stop ongoing compute billing by deleting the Cloud Run service
run gcloud run services delete "$SERVICE" \
  --project="$PROJECT" \
  --region="$REGION" \
  --quiet

# 2. Delete Artifact Registry repository used by cloudbuild.yaml
run gcloud artifacts repositories delete "$AR_REPO" \
  --project="$PROJECT" \
  --location="$REGION" \
  --quiet

# 3. Clean up source-deploy image package created by `gcloud run deploy --source .` (keeps repo intact if shared)
run gcloud artifacts packages delete "$SERVICE" \
  --project="$PROJECT" \
  --location="$REGION" \
  --repository="$SOURCE_AR_REPO" \
  --quiet

# 4. Optional: delete Secret Manager secrets (only when explicitly requested)
if [ "$DELETE_SECRETS" = true ]; then
  run gcloud secrets delete gemini-api-key --project="$PROJECT" --quiet
  run gcloud secrets delete auth-secret --project="$PROJECT" --quiet
fi

# 5. Optional: delete dedicated runtime service account (only when explicitly requested)
if [ "$DELETE_SA" = true ]; then
  run gcloud iam service-accounts delete "$RUNTIME_SA" --project="$PROJECT" --quiet
fi

echo "Done. Verify no billable Cloud Run services remain:"
echo "  gcloud run services list --project=$PROJECT --region=$REGION"
