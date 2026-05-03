# NVIDIA Brev vLLM Setup

Reusable Brev Launchable setup for running an OpenAI-compatible vLLM server on a single NVIDIA GPU instance.

The setup installs the required system and Python packages, checks Hugging Face access, downloads model weights, stages helper scripts in `/workspace`, and writes a runtime environment file at `/workspace/vllm.env`.

## What This Creates

- A local vLLM API server script at `/workspace/start_vllm_server.sh`
- A setup validation script at `/workspace/test_setup.sh`
- A vLLM smoke test at `/workspace/smoke_test_vllm.py`
- An optional FastAPI proxy example at `/workspace/example-service`
- A model cache directory, defaulting to `/models/<model-slug>`
- Runtime config in `/workspace/vllm.env`

## Brev Launchable Setup

Use these settings when creating a Brev Launchable:

- Code source: `https://github.com/binzhango/nvidia-brev-setup.git`
- Runtime mode: VM Mode with Ubuntu/CUDA
- Setup script: paste the contents of `launchable-bootstrap.sh`
- Networking: expose port `8000` for vLLM and optionally port `8080` for the example service
- Disk: at least `80GB` recommended for the default 7B model

The bootstrap script locates the repo checkout when Brev provides one. If it cannot find the repo locally, it clones this repository and runs `brev-vllm-base/setup.sh`.

## Python CLI

This repo also provides a small Python CLI so future projects can install and run the setup without copying `brev-vllm-base/` into each repo.

Install from GitHub:

```bash
python3 -m pip install --user git+https://github.com/binzhango/nvidia-brev-setup.git
```

Make sure user-installed scripts are on `PATH`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Run the full setup:

```bash
brev-vllm install
```

Useful CLI commands:

```bash
brev-vllm install
brev-vllm start
brev-vllm test
brev-vllm smoke-test
brev-vllm example-service
brev-vllm curl
brev-vllm routes
```

You can pass common setup options directly:

```bash
brev-vllm install \
  --model-id Qwen/Qwen2.5-7B-Instruct \
  --workspace-dir /workspace \
  --vllm-port 8000 \
  --max-model-len 8192
```

For a Brev Launchable that uses the CLI, the setup script can be as small as:

```bash
#!/bin/bash
set -euo pipefail

python3 -m pip install --user git+https://github.com/binzhango/nvidia-brev-setup.git
export PATH="$HOME/.local/bin:$PATH"
brev-vllm install
```

## Copy This Into A New Repo

If you fork or copy this setup into another repository, update the bootstrap before pasting it into a new Brev Launchable.

For a full repo copy with the same folder layout, change only `REPO_URL` in `launchable-bootstrap.sh`:

```bash
REPO_URL="${REPO_URL:-https://github.com/<your-org>/<your-repo>.git}"
```

`REPO_NAME` is inferred from `REPO_URL`, so it does not need to be edited unless your Brev checkout directory uses a different name. If needed, set it explicitly:

```bash
REPO_NAME="${REPO_NAME:-<your-repo>}"
```

If you move `setup.sh`, update `SETUP_RELATIVE_PATH` too:

```bash
SETUP_RELATIVE_PATH="${SETUP_RELATIVE_PATH:-brev-vllm-base/setup.sh}"
```

Examples:

```bash
# If setup.sh is at the repo root:
SETUP_RELATIVE_PATH="${SETUP_RELATIVE_PATH:-setup.sh}"

# If you renamed the bundle folder:
SETUP_RELATIVE_PATH="${SETUP_RELATIVE_PATH:-my-vllm-setup/setup.sh}"
```

The safest pattern is to keep `launchable-bootstrap.sh` at the repo root and keep the `brev-vllm-base/` folder intact. Then a new repo usually only needs the `REPO_URL` change.

## Configuration

The default model is:

```bash
Qwen/Qwen2.5-7B-Instruct
```

Common environment overrides:

```bash
export MODEL_ID="Qwen/Qwen2.5-7B-Instruct"
export MODEL_CACHE_DIR="/models/qwen-qwen2.5-7b-instruct"
export VLLM_PORT="8000"
export VLLM_MAX_MODEL_LEN="8192"
export VLLM_GPU_MEMORY_UTILIZATION="0.85"
```

For gated Hugging Face models, provide a token before setup:

```bash
export HF_TOKEN="hf_..."
```

or:

```bash
export HUGGINGFACE_HUB_TOKEN="hf_..."
```

## Start vLLM

After setup completes, SSH into the instance and run:

```bash
bash /workspace/test_setup.sh
bash /workspace/start_vllm_server.sh
```

The vLLM server listens on:

```text
http://localhost:8000/v1
```

## Verify The Endpoint

List available models:

```bash
curl -s http://localhost:8000/v1/models | jq
```

Send a chat completion request:

```bash
curl -s http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "/models/qwen-qwen2.5-7b-instruct",
    "messages": [
      {
        "role": "user",
        "content": "Say hello in one sentence and confirm vLLM is working."
      }
    ],
    "max_tokens": 80,
    "temperature": 0.2
  }' | jq
```

If the model id differs, use the `id` returned by `/v1/models` as the `"model"` value.

## vLLM API Routes

When the server starts, vLLM exposes docs, health checks, OpenAI-compatible APIs, and a few vLLM-specific utility routes on port `8000`.

Useful discovery and health endpoints:

- `GET /docs`: interactive Swagger API docs
- `GET /redoc`: ReDoc API docs
- `GET /openapi.json`: OpenAPI schema
- `GET /health`: health check
- `GET /version`: vLLM version information
- `GET /metrics`: Prometheus-style server metrics
- `GET /ping` or `POST /ping`: lightweight liveness check
- `GET /load`: current server load information
- `GET /v1/models`: list loaded models

Primary generation endpoints:

- `POST /v1/chat/completions`: OpenAI-compatible chat completions API
- `POST /v1/chat/completions/batch`: batch chat completions API
- `POST /v1/completions`: OpenAI-compatible text completions API
- `POST /v1/responses`: OpenAI-style responses API
- `GET /v1/responses/{response_id}`: fetch a response by id
- `POST /v1/responses/{response_id}/cancel`: cancel an in-flight response
- `POST /v1/messages`: Anthropic-style messages API
- `POST /v1/messages/count_tokens`: count tokens for a messages request
- `POST /inference/v1/generate`: NVIDIA-style generate endpoint
- `POST /invocations`: generic inference invocation endpoint

Tokenization and rendering helpers:

- `POST /tokenize`: tokenize input text
- `POST /detokenize`: convert tokens back to text
- `POST /v1/chat/completions/render`: render a chat prompt without generating
- `POST /v1/completions/render`: render a completion prompt without generating
- `POST /generative_scoring`: score/generate logprob-oriented outputs

Elastic expert-parallel scaling routes:

- `POST /scale_elastic_ep`: request elastic expert-parallel scaling
- `POST /is_scaling_elastic_ep`: check whether elastic scaling is active

## Optional Example Service

Start the FastAPI proxy service:

```bash
bash /workspace/example-service/run.sh
```

It listens on:

```text
http://localhost:8080
```

Test it with:

```bash
curl -s http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Give me one practical use case for vLLM on Brev.",
    "max_tokens": 120
  }' | jq
```

## Useful Files

- `launchable-bootstrap.sh`: small Brev Launchable entrypoint
- `brev-vllm-base/setup.sh`: main environment setup script
- `brev-vllm-base/assets/start_vllm_server.sh`: starts the vLLM OpenAI-compatible API server
- `brev-vllm-base/assets/test_setup.sh`: validates GPU, CUDA, Python packages, and model weights
- `brev-vllm-base/assets/smoke_test_vllm.py`: Python smoke test for vLLM
- `brev-vllm-base/assets/example-service`: minimal FastAPI proxy service
- `brev-vllm-base/BREV_CONFIG.md`: concise Brev Launchable configuration notes
