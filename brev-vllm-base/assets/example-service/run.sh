#!/bin/bash
set -euo pipefail

if [ -f /workspace/vllm.env ]; then
    # shellcheck disable=SC1091
    source /workspace/vllm.env
fi

export VLLM_BASE_URL="${VLLM_BASE_URL:-http://localhost:8000/v1}"
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting example service on http://localhost:8080"
uvicorn main:app --host 0.0.0.0 --port 8080 --reload --app-dir "$APP_DIR" --reload-dir "$APP_DIR"
