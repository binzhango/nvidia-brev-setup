"""Smoke test for a local vLLM OpenAI-compatible server."""

from __future__ import annotations

import os
import sys

import httpx

BASE_URL = os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1")
PROMPT = os.environ.get(
    "VLLM_SMOKE_TEST_PROMPT",
    "Reply with exactly three words: service is ready",
)


def test() -> None:
    root = BASE_URL.removesuffix("/v1")

    response = httpx.get(f"{root}/health", timeout=10)
    assert response.status_code == 200, f"Health check failed: {response.status_code}"
    print("✓ Health check passed")

    response = httpx.get(f"{BASE_URL}/models", timeout=10)
    response.raise_for_status()
    models = response.json()["data"]
    assert models, "No models returned by /models"
    model_id = models[0]["id"]
    print(f"✓ Model available: {model_id}")

    response = httpx.post(
        f"{BASE_URL}/chat/completions",
        json={
            "model": model_id,
            "messages": [{"role": "user", "content": PROMPT}],
            "max_tokens": 32,
            "temperature": 0.1,
        },
        timeout=60,
    )
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]["content"]
    print(f"✓ Chat completion: {message}")


if __name__ == "__main__":
    try:
        test()
    except httpx.ConnectError:
        print("✗ Cannot connect to the vLLM server.")
        print("  Run: bash /workspace/start_vllm_server.sh")
        print("  Then wait for the model to load and retry.")
        sys.exit(1)
