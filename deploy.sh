#!/bin/bash
# Deploys BharatSahayak to Cloud Run in Mumbai (asia-south1).
# Usage, from the project folder:  bash deploy.sh YOUR-PROJECT-ID
# Needs: gcloud installed and signed in (gcloud auth login) with the account that holds the event credits,
# and the Gemini key in .env. The key goes into Secret Manager; it is never printed or put in the image.
set -euo pipefail
PROJECT="${1:?Give the Google Cloud project id: bash deploy.sh YOUR-PROJECT-ID}"
REGION="${REGION:-asia-south1}"
SERVICE="${SERVICE:-bharatsahayak}"

# Find gcloud even when the Homebrew install didn't add it to PATH.
if ! command -v gcloud >/dev/null 2>&1; then
  for d in /opt/homebrew/share/google-cloud-sdk/bin /usr/local/share/google-cloud-sdk/bin \
           /opt/homebrew/Caskroom/google-cloud-sdk/latest/google-cloud-sdk/bin "$HOME/google-cloud-sdk/bin"; do
    [ -x "$d/gcloud" ] && { export PATH="$d:$PATH"; break; }
  done
fi
command -v gcloud >/dev/null 2>&1 || { echo "gcloud not found. Install it (brew install --cask google-cloud-sdk) or add its bin folder to PATH."; exit 1; }

# gcloud needs a working Python (3.10 to 3.13). Use a Python 3.12 if one is around and none is set.
if [ -z "${CLOUDSDK_PYTHON:-}" ]; then
  for py in /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12 "$(command -v python3.12 || true)" \
            "$(command -v uv >/dev/null 2>&1 && uv python find 3.12 2>/dev/null || true)" "$PWD/.venv/bin/python"; do
    if [ -n "$py" ] && [ -x "$py" ] && "$py" -c 'import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,13))' 2>/dev/null; then
      export CLOUDSDK_PYTHON="$py"; break
    fi
  done
fi
gcloud --version >/dev/null 2>&1 || { echo "gcloud can't start. Set CLOUDSDK_PYTHON to a Python 3.12, e.g. export CLOUDSDK_PYTHON=\$(uv python find 3.12)"; exit 1; }
echo "Using $(command -v gcloud) with Python ${CLOUDSDK_PYTHON:-default}"

echo "Account: $(gcloud config get-value account 2>/dev/null)   Project: $PROJECT   Region: $REGION"
gcloud config set project "$PROJECT" >/dev/null
echo "Billing linked: $(gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)' 2>/dev/null || echo 'could not check')"

echo "Turning on the APIs (takes a minute the first time)..."
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com

echo "Storing the Gemini key in Secret Manager..."
KEY="$(grep '^GOOGLE_API_KEY=' .env | cut -d= -f2-)"
[ -n "$KEY" ] || { echo "No GOOGLE_API_KEY in .env"; exit 1; }
if gcloud secrets describe gemini-api-key >/dev/null 2>&1; then
  printf '%s' "$KEY" | gcloud secrets versions add gemini-api-key --data-file=- >/dev/null
else
  printf '%s' "$KEY" | gcloud secrets create gemini-api-key --replication-policy=automatic --data-file=- >/dev/null
fi
unset KEY
NUMBER="$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')"
gcloud secrets add-iam-policy-binding gemini-api-key \
  --member="serviceAccount:${NUMBER}-compute@developer.gserviceaccount.com" \
  --role=roles/secretmanager.secretAccessor >/dev/null

# Login and the other extras: passed on only if .env sets them (see docs/LOGIN_SETUP.md). None of these is a secret.
LOGIN_VARS=""
for name in LOGIN_MODE GUEST_LINK FIREBASE_PROJECT_ID FIREBASE_WEB_API_KEY FIREBASE_APP_ID; do
  value="$(grep "^${name}=" .env | cut -d= -f2- || true)"
  if [ -n "$value" ]; then LOGIN_VARS="${LOGIN_VARS},${name}=${value}"; fi
done
# Turn all extras off with:  ACCOUNT_FEATURES=none bash deploy.sh YOUR-PROJECT-ID
if [ -n "${ACCOUNT_FEATURES:-}" ]; then LOGIN_VARS="${LOGIN_VARS},ACCOUNT_FEATURES=${ACCOUNT_FEATURES}"; fi

echo "Building and deploying (3-6 minutes)..."
# Languages to offer (commas would split gcloud's list, so they are sent as semicolons)
LANGS="${LANGUAGES:-$(grep '^LANGUAGES=' .env | cut -d= -f2- || true)}"; LANGS="${LANGS:-en,hi,te}"; LANGS="${LANGS//,/;}"
gcloud run deploy "$SERVICE" --source . --region "$REGION" --allow-unauthenticated \
  --min-instances 1 --max-instances 1 --memory 1Gi --timeout 300 --no-cpu-throttling \
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=FALSE,DAILY_REQUEST_LIMIT=400,GEMINI4=${GEMINI4:-review},PHOTO_PREFILL=${PHOTO_PREFILL:-false},LANGUAGES=${LANGS}${LOGIN_VARS}" \
  --set-secrets GOOGLE_API_KEY=gemini-api-key:latest

URL="$(gcloud run services describe "$SERVICE" --region "$REGION" --format='value(status.url)')"
echo "Live at: $URL"
curl -s "$URL/healthz"; echo
