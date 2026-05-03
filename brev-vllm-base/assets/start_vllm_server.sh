#!/bin/bash
set -euo pipefail

if [ -f /workspace/vllm.env ]; then
    # shellcheck disable=SC1091
    source /workspace/vllm.env
fi

MODEL_PATH="${MODEL_PATH:-/models/model}"
VLLM_HOST="${VLLM_HOST:-0.0.0.0}"
VLLM_PORT="${VLLM_PORT:-8000}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-8192}"
VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"

echo "Starting vLLM server..."
echo "Model path: $MODEL_PATH"
echo "API docs: http://localhost:$VLLM_PORT/docs"
echo "OpenAI-compatible endpoint: http://localhost:$VLLM_PORT/v1"

python3 -m vllm.entrypoints.openai.api_server \
    --model "$MODEL_PATH" \
    --host "$VLLM_HOST" \
    --port "$VLLM_PORT" \
    --max-model-len "$VLLM_MAX_MODEL_LEN" \
    --gpu-memory-utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
    --dtype auto
