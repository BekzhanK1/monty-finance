#!/usr/bin/env bash
# Local preview of the whole app without Telegram: backend on a throwaway SQLite DB with dev
# login and demo data, frontend logging in as that demo user.
#
#   make preview            # backend :8011, frontend http://localhost:5174
#   PREVIEW_PYTHON=/path/to/python3.11 make preview
#
# Never touches production: STAGE=DEV forces SQLite, and Telegram/OpenAI keys are blanked so
# nothing is sent anywhere. Data lives in monty-backend/.preview/ (git-ignored); delete it to reset.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${PREVIEW_PYTHON:-$ROOT/monty-backend/.venv/bin/python}"
DATA="$ROOT/monty-backend/.preview"
API_PORT="${PREVIEW_API_PORT:-8011}"
WEB_PORT="${PREVIEW_WEB_PORT:-5174}"
mkdir -p "$DATA"

export STAGE=DEV
export DEV_DATABASE_URL="sqlite:///$DATA/preview.db"
export ENABLE_DEV_AUTH=true DEV_AUTH_USER_ID=1
export TELEGRAM_BOT_TOKEN= TELEGRAM_CHAT_ID= OPENAI_API_KEY=
export JWT_SECRET_KEY=preview-only-not-a-secret
export MEDIA_DIR="$DATA/media"
export PYTHONDONTWRITEBYTECODE=1

cleanup() { kill "${API_PID:-}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

cd "$ROOT/monty-backend"
"$PY" -m uvicorn app.main:app --port "$API_PORT" --reload > "$DATA/backend.log" 2>&1 &
API_PID=$!
for _ in $(seq 1 60); do
  curl -sf "http://localhost:$API_PORT/health" >/dev/null && break
  sleep 0.5
done
curl -sf "http://localhost:$API_PORT/health" >/dev/null || { echo "backend did not start, see $DATA/backend.log"; exit 1; }
PREVIEW_API="http://localhost:$API_PORT" "$PY" "$ROOT/scripts/preview/seed.py"

# Vite needs Node 20+; non-interactive shells often see the system Node, so fall back to nvm.
node_major() { node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0; }
if [ "$(node_major)" -lt 20 ] && [ -s "${NVM_DIR:-$HOME/.nvm}/nvm.sh" ]; then
  # shellcheck disable=SC1091
  . "${NVM_DIR:-$HOME/.nvm}/nvm.sh" && nvm use --silent default >/dev/null
fi
[ "$(node_major)" -ge 20 ] || { echo "Node 20+ is required for Vite (found $(node -v 2>/dev/null))"; exit 1; }

cd "$ROOT/monty-frontend"
VITE_API_URL="http://localhost:$API_PORT" VITE_DEV_BYPASS_AUTH=true npx vite --port "$WEB_PORT" --strictPort
