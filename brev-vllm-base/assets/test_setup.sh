#!/bin/bash
set -euo pipefail

if [ -f /workspace/vllm.env ]; then
    # shellcheck disable=SC1091
    source /workspace/vllm.env
fi

MODEL_PATH="${MODEL_PATH:-/models/model}"

echo "============================================="
echo "  Environment Validation"
echo "============================================="

PASS=0
FAIL=0

check() {
    if eval "$2" > /dev/null 2>&1; then
        echo "  ✓ $1"
        ((PASS++))
    else
        echo "  ✗ $1"
        ((FAIL++))
    fi
}

check "NVIDIA GPU detected"   "nvidia-smi"
check "CUDA available"        "python3 -c 'import torch; assert torch.cuda.is_available()'"
check "vLLM installed"        "python3 -c 'import vllm'"
check "Transformers installed" "python3 -c 'import transformers'"
check "Model weights present" "test -d \"$MODEL_PATH\""

echo "---------------------------------------------"
echo "  Results: $PASS passed, $FAIL failed"
if [ "$FAIL" -eq 0 ]; then
    echo "  All checks passed."
else
    echo "  Some checks failed."
fi
echo "============================================="
