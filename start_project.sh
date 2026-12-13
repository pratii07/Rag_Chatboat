#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-$PROJECT_ROOT/venv/bin/python}"

if command -v redis-cli >/dev/null 2>&1 && ! redis-cli ping >/dev/null 2>&1; then
    if command -v redis-server >/dev/null 2>&1; then
        redis-server --daemonize yes
        echo "Redis: http://localhost:6379"
    fi
elif redis-cli ping >/dev/null 2>&1; then
    echo "Redis: http://localhost:6379"
fi

if [[ ! -x "$PYTHON" ]]; then
  PYTHON="$(command -v python3)"
fi

if ! "$PYTHON" -c 'import chromadb, dotenv, fastapi, openai, sentence_transformers, uvicorn' >/dev/null 2>&1; then
  echo "Backend dependencies are missing. Run: \"$PYTHON\" -m pip install -r requirements.txt"
  exit 1
fi

if [[ ! -x "$PROJECT_ROOT/frontend/node_modules/.bin/vite" ]]; then
  echo "Frontend dependencies are missing. Run: npm --prefix frontend install"
  exit 1
fi

"$PYTHON" -m uvicorn backend.main:app --app-dir "$PROJECT_ROOT" --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
(cd "$PROJECT_ROOT/frontend" && npm run dev -- --host 0.0.0.0) &
FRONTEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:5173"
wait
