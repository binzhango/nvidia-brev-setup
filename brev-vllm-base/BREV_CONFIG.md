# Brev Launchable Configuration — vLLM Base

Use these settings when creating a reusable Brev Launchable for a single-node vLLM service.

## Step 1: Files & Runtime
- **Code source:** Git repository
- **Runtime mode:** VM Mode (Ubuntu 22.04 with CUDA)

## Step 2: Environment Configuration
- **Setup script:** Paste contents of `setup.sh` from this directory
- Full SSH access enabled

## Step 3: Jupyter & Networking
- **Jupyter:** Optional
- **Networking:**
  - Port 8000 (vLLM API)
  - Port 8080 (optional example FastAPI service)

## Step 4: Compute Selection
- **GPU:** Choose based on your model size
- **Disk:** At least 80GB recommended

## Notes
- Default model: `Qwen/Qwen2.5-7B-Instruct`
- Override model settings with environment variables such as `MODEL_ID`, `MODEL_CACHE_DIR`, `VLLM_PORT`, and `VLLM_MAX_MODEL_LEN`
- If you use a gated Hugging Face model, set `HF_TOKEN` or `HUGGINGFACE_HUB_TOKEN`
