#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
E2E_PY="${E2E_PYTHON:-$ROOT/e2e/.venv/bin/python}"
BACKEND_PY="$ROOT/.venv/bin/python"
MOCK_PORT=9100
BACKEND_PORT=8100
FRONTEND_PORT=3100

if [ ! -x "$E2E_PY" ]; then
  echo "E2E environment missing. Create it with:" >&2
  echo "  python3 -m venv e2e/.venv && e2e/.venv/bin/pip install -r e2e/requirements.txt && e2e/.venv/bin/playwright install chromium" >&2
  exit 2
fi
if [ ! -x "$BACKEND_PY" ]; then
  echo "Backend environment missing at .venv; see docs/running-locally.md." >&2
  exit 2
fi
if [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "Frontend dependencies missing; run: cd frontend && npm ci" >&2
  exit 2
fi
for port in $MOCK_PORT $BACKEND_PORT $FRONTEND_PORT; do
  if lsof -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is already in use; stop whatever is using it and retry." >&2
    exit 2
  fi
done

WORK="$(mktemp -d)"
cleanup() {
  kill $(jobs -p) 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT

"$E2E_PY" "$ROOT/e2e/mock_vendors.py" "$MOCK_PORT" "$WORK/vendor.log" &

(
  cd "$ROOT/backend"
  DATABASE_URL="sqlite:///$WORK/e2e.db" STORAGE_DIR="$WORK/storage" RATE_LIMIT_ENABLED=false \
    STT_PROVIDER=sarvam TTS_PROVIDER=sarvam LLM_PROVIDER=anthropic \
    SARVAM_API_KEY=e2e-sarvam ANTHROPIC_API_KEY=e2e-anthropic \
    SARVAM_STT_URL="http://127.0.0.1:$MOCK_PORT/speech-to-text" \
    SARVAM_TTS_URL="http://127.0.0.1:$MOCK_PORT/text-to-speech" \
    ANTHROPIC_BASE_URL="http://127.0.0.1:$MOCK_PORT" \
    exec "$BACKEND_PY" -m uvicorn app.main:app --port "$BACKEND_PORT" --log-level warning
) &

(
  cd "$ROOT/frontend"
  BACKEND_URL="http://127.0.0.1:$BACKEND_PORT" exec npx next dev -p "$FRONTEND_PORT" >"$WORK/frontend.log" 2>&1
) &

for _ in $(seq 1 60); do
  if curl -fs -o /dev/null "http://localhost:$FRONTEND_PORT/" && curl -fs -o /dev/null "http://127.0.0.1:$BACKEND_PORT/ready"; then
    break
  fi
  sleep 2
done

"$E2E_PY" "$ROOT/e2e/test_flows.py" "http://localhost:$FRONTEND_PORT" "$WORK/vendor.log" "$WORK"
