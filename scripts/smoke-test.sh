#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

cd "$ROOT_DIR/backend"

uv run uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8000 > /tmp/backend.log 2>&1 &

BACKEND_PID=$!

cd "$ROOT_DIR/frontend"

export BACKEND_URL=http://127.0.0.1:8000

npm run start -- --port 3000 \
  > /tmp/frontend.log 2>&1 &

FRONTEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}

trap cleanup EXIT

wait_for_server() {
  local url="$1"

  for i in $(seq 1 60); do
    if curl -fsS "$url" > /dev/null; then
      return 0
    fi

    sleep 1
  done

  echo "Server startup failed: $url"

  cat /tmp/backend.log
  cat /tmp/frontend.log

  return 1
}

wait_for_server http://127.0.0.1:8000/api/health
wait_for_server http://127.0.0.1:3000

echo "Testing API through Next.js..."

HEALTH_RESPONSE=$(curl -fsS \
  http://127.0.0.1:3000/api/health)

echo "$HEALTH_RESPONSE" | \
  python3 -c 'import json,sys; assert json.load(sys.stdin)["status"] == "ok"'

HELLO_RESPONSE=$(curl -fsS \
  -X POST http://127.0.0.1:3000/api/hello \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice"}')

echo "$HELLO_RESPONSE" | \
  python3 -c 'import json,sys; assert json.load(sys.stdin)["message"] == "こんにちは、Aliceさん！"'

echo "Integration tests passed."