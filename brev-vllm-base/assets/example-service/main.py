"""
Minimal FastAPI service that forwards chat requests to a local vLLM server.
"""

from __future__ import annotations

import os

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="vLLM Proxy Service", version="0.1.0")
VLLM_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1")
DEFAULT_MODEL = os.environ.get("VLLM_MODEL")


class ChatRequest(BaseModel):
    message: str
    system_prompt: str = "You are a helpful assistant."
    max_tokens: int = 512
    model: str | None = None


@app.get("/health")
async def health():
    return {"status": "ok", "backend": VLLM_BASE_URL}


@app.get("/models")
async def models():
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{VLLM_BASE_URL}/models", timeout=30)
        response.raise_for_status()
        return response.json()


@app.post("/chat")
async def chat(req: ChatRequest):
    async with httpx.AsyncClient() as client:
        model_name = req.model or DEFAULT_MODEL
        if not model_name:
            response = await client.get(f"{VLLM_BASE_URL}/models", timeout=30)
            response.raise_for_status()
            model_name = response.json()["data"][0]["id"]

        response = await client.post(
            f"{VLLM_BASE_URL}/chat/completions",
            json={
                "model": model_name,
                "messages": [
                    {"role": "system", "content": req.system_prompt},
                    {"role": "user", "content": req.message},
                ],
                "max_tokens": req.max_tokens,
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()
