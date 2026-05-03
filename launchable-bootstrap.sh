#!/bin/bash
# =============================================================================
# Brev Launchable Bootstrap
# Small entrypoint for the Brev Launchables web UI.
# =============================================================================

set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/binzhango/nvidia-brev-setup.git}"
REPO_NAME_DEFAULT="$(basename "${REPO_URL%.git}")"
REPO_NAME="${REPO_NAME:-$REPO_NAME_DEFAULT}"
SETUP_RELATIVE_PATH="${SETUP_RELATIVE_PATH:-brev-vllm-base/setup.sh}"

find_setup_script() {
    local base=""

    for base in "$PWD" /workspace "$HOME"; do
        if [ -f "$base/$SETUP_RELATIVE_PATH" ]; then
            echo "$base/$SETUP_RELATIVE_PATH"
            return 0
        fi
        if [ -f "$base/$REPO_NAME/$SETUP_RELATIVE_PATH" ]; then
            echo "$base/$REPO_NAME/$SETUP_RELATIVE_PATH"
            return 0
        fi
    done

    return 1
}

if setup_script="$(find_setup_script)"; then
    echo "Using existing repo checkout: $setup_script"
    bash "$setup_script"
    exit 0
fi

echo "Repo checkout not found locally. Cloning from GitHub..."
TMP_DIR="$(mktemp -d)"
git clone --depth 1 "$REPO_URL" "$TMP_DIR/$REPO_NAME"

setup_script="$TMP_DIR/$REPO_NAME/$SETUP_RELATIVE_PATH"
if [ ! -f "$setup_script" ]; then
    echo "Setup script not found after clone: $setup_script"
    exit 1
fi

bash "$setup_script"
