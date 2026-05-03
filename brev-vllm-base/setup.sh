#!/bin/bash
# =============================================================================
# Brev vLLM Base Environment
# Reusable setup for a single-node vLLM service on a Brev GPU instance.
# =============================================================================

set -euo pipefail

BUNDLE_SUBDIR="${BUNDLE_SUBDIR:-brev-vllm-base}"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
MODEL_ID="${MODEL_ID:-Qwen/Qwen2.5-7B-Instruct}"
CONNECTIVITY_MODEL_ID="${CONNECTIVITY_MODEL_ID:-bert-base-uncased}"
MODEL_SLUG_DEFAULT="$(printf '%s' "$MODEL_ID" | tr '[:upper:]' '[:lower:]' | sed 's|/|-|g')"
MODEL_SLUG="${MODEL_SLUG:-$MODEL_SLUG_DEFAULT}"
MODEL_CACHE_DIR="${MODEL_CACHE_DIR:-/models/$MODEL_SLUG}"
VLLM_HOST="${VLLM_HOST:-0.0.0.0}"
VLLM_PORT="${VLLM_PORT:-8000}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-8192}"
VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
INSTALL_EXAMPLE_SERVICE="${INSTALL_EXAMPLE_SERVICE:-1}"
SEARCH_ROOTS=(
    "$PWD"
    "$PWD/2026-04-25-vLLM-hackathon"
    "$WORKSPACE_DIR"
    "$HOME"
)

add_user_local_bin_to_path() {
    local path_line='export PATH="$HOME/.local/bin:$PATH"'
    local rc_file=""

    mkdir -p "$HOME/.local/bin"

    case ":$PATH:" in
        *":$HOME/.local/bin:"*) ;;
        *) export PATH="$HOME/.local/bin:$PATH" ;;
    esac

    for rc_file in "$HOME/.bashrc" "$HOME/.profile"; do
        touch "$rc_file"
        if ! grep -Fq "$path_line" "$rc_file"; then
            {
                echo ""
                echo "# Added by Brev vLLM setup so pip-installed CLIs are available."
                echo "$path_line"
            } >> "$rc_file"
        fi
    done
}

ensure_writable_dir() {
    local dir="$1"

    if mkdir -p "$dir" 2>/dev/null; then
        return 0
    fi

    if ! command -v sudo >/dev/null 2>&1; then
        echo "✗ Cannot create $dir and sudo is unavailable."
        exit 1
    fi

    sudo mkdir -p "$dir"
    sudo chown -R "$(id -u):$(id -g)" "$dir"

    if [ ! -w "$dir" ]; then
        echo "✗ Directory exists but is not writable: $dir"
        exit 1
    fi
}

echo "============================================="
echo "  Brev vLLM Base Environment"
echo "  Setting up your GPU instance..."
echo "============================================="

find_bundle_root() {
    local candidate=""

    for candidate in \
        "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd 2>/dev/null)" \
        "${SEARCH_ROOTS[0]}/$BUNDLE_SUBDIR" \
        "${SEARCH_ROOTS[1]}/$BUNDLE_SUBDIR" \
        "${SEARCH_ROOTS[2]}/$BUNDLE_SUBDIR" \
        "${SEARCH_ROOTS[3]}/$BUNDLE_SUBDIR"; do
        if [ -n "$candidate" ] && [ -d "$candidate/assets" ] && [ -d "$candidate/scripts" ]; then
            echo "$candidate"
            return 0
        fi
    done

    while IFS= read -r candidate; do
        if [ -d "$candidate/assets" ] && [ -d "$candidate/scripts" ]; then
            echo "$candidate"
            return 0
        fi
    done < <(
        find "${SEARCH_ROOTS[@]}" -maxdepth 5 -type d -path "*/$BUNDLE_SUBDIR" 2>/dev/null
    )

    echo "✗ Could not locate bundle assets for $BUNDLE_SUBDIR."
    echo "  Use this repo as the Brev code source before running setup.sh."
    exit 1
}

BUNDLE_ROOT="$(find_bundle_root)"
ASSETS_DIR="$BUNDLE_ROOT/assets"
HELPERS_DIR="$BUNDLE_ROOT/scripts"

install_system_packages() {
    echo "[1/7] Installing system packages..."
    sudo apt-get update -qq
    sudo apt-get install -y -qq git curl wget jq htop tmux tree
}

prepare_runtime_dirs() {
    echo "[2/7] Preparing runtime directories..."
    add_user_local_bin_to_path
    ensure_writable_dir "$WORKSPACE_DIR"
    ensure_writable_dir "$MODEL_CACHE_DIR"
}

install_python_packages() {
    echo "[3/7] Installing Python packages..."
    pip install --upgrade pip -q
    pip install --break-system-packages -q \
        vllm \
        torch \
        transformers \
        huggingface_hub \
        fastapi \
        uvicorn \
        httpx \
        jupyter \
        ipywidgets \
        rich
}

ensure_hf_access() {
    local hf_access_status=0

    echo "[4/7] Checking Hugging Face connectivity and model access..."
    export HUGGINGFACE_HUB_TOKEN="${HUGGINGFACE_HUB_TOKEN:-${HF_TOKEN:-}}"

    if python3 "$HELPERS_DIR/hf_access.py" preflight \
        --model-id "$MODEL_ID" \
        --connectivity-model "$CONNECTIVITY_MODEL_ID"; then
        hf_access_status=0
    else
        hf_access_status=$?
    fi

    if [ "$hf_access_status" -eq 20 ] || [ "$hf_access_status" -eq 22 ]; then
        echo "      Setup cannot continue until this instance can reach huggingface.co."
        exit 1
    fi

    if [ "$hf_access_status" -ne 21 ]; then
        return 0
    fi

    if [ -n "${HUGGINGFACE_HUB_TOKEN:-}" ]; then
        echo "      A Hugging Face token was provided, but it does not have access to $MODEL_ID."
        exit 1
    fi

    if [ ! -t 0 ]; then
        echo "      Re-run setup with HF_TOKEN or HUGGINGFACE_HUB_TOKEN set to a token"
        echo "      that has approved access to $MODEL_ID."
        exit 1
    fi

    echo "      Enter a Hugging Face token with approved access to $MODEL_ID."
    echo "      The token will only be used for this setup session."
    read -r -s -p "HF token: " hf_token
    echo ""

    if [ -z "$hf_token" ]; then
        echo "      No token entered. Exiting setup."
        exit 1
    fi

    export HUGGINGFACE_HUB_TOKEN="$hf_token"
    export HF_TOKEN="$hf_token"

    python3 "$HELPERS_DIR/hf_access.py" verify-token --model-id "$MODEL_ID"
}

prefetch_model() {
    echo "[5/7] Downloading model weights..."
    ensure_writable_dir "$MODEL_CACHE_DIR"
    python3 "$HELPERS_DIR/prefetch_model.py" \
        --model-id "$MODEL_ID" \
        --local-dir "$MODEL_CACHE_DIR" \
        --token "${HUGGINGFACE_HUB_TOKEN:-}" \
        --ignore-pattern "*.pth" \
        --ignore-pattern "original/**"
}

write_runtime_env() {
    cat > "$WORKSPACE_DIR/vllm.env" <<EOF
MODEL_ID="$MODEL_ID"
MODEL_PATH="$MODEL_CACHE_DIR"
VLLM_HOST="$VLLM_HOST"
VLLM_PORT="$VLLM_PORT"
VLLM_MAX_MODEL_LEN="$VLLM_MAX_MODEL_LEN"
VLLM_GPU_MEMORY_UTILIZATION="$VLLM_GPU_MEMORY_UTILIZATION"
VLLM_BASE_URL="http://localhost:$VLLM_PORT/v1"
EOF
}

stage_workspace_assets() {
    echo "[6/7] Staging workspace assets..."
    ensure_writable_dir "$WORKSPACE_DIR"

    write_runtime_env
    install -m 0755 "$ASSETS_DIR/start_vllm_server.sh" "$WORKSPACE_DIR/start_vllm_server.sh"
    install -m 0644 "$ASSETS_DIR/smoke_test_vllm.py" "$WORKSPACE_DIR/smoke_test_vllm.py"
    install -m 0755 "$ASSETS_DIR/test_setup.sh" "$WORKSPACE_DIR/test_setup.sh"

    if [ "$INSTALL_EXAMPLE_SERVICE" = "1" ]; then
        mkdir -p "$WORKSPACE_DIR/example-service"
        install -m 0644 "$ASSETS_DIR/example-service/main.py" "$WORKSPACE_DIR/example-service/main.py"
        install -m 0755 "$ASSETS_DIR/example-service/run.sh" "$WORKSPACE_DIR/example-service/run.sh"
    fi
}

print_summary() {
    echo "[7/7] Setup complete!"
    echo ""
    echo "============================================="
    echo "  Environment ready!"
    echo ""
    echo "  Model ID:   $MODEL_ID"
    echo "  Model path: $MODEL_CACHE_DIR"
    echo "  API:        http://localhost:$VLLM_PORT/v1"
    echo ""
    echo "  Quick start:"
    echo "    1. bash /workspace/test_setup.sh"
    echo "    2. bash /workspace/start_vllm_server.sh"
    echo "    3. python3 /workspace/smoke_test_vllm.py"
    if [ "$INSTALL_EXAMPLE_SERVICE" = "1" ]; then
        echo "    4. bash /workspace/example-service/run.sh"
    fi
    echo "============================================="
}

install_system_packages
prepare_runtime_dirs
install_python_packages
ensure_hf_access
prefetch_model
stage_workspace_assets
print_summary
