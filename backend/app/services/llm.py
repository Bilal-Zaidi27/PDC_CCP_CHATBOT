"""Streaming clients for Ollama and for OpenAI-compatible APIs."""
import json
from collections.abc import AsyncIterator

import httpx

from app.core.config import settings
from app.core.database import kv_get

TIMEOUT = httpx.Timeout(300, connect=5)


class LLMError(RuntimeError):
    """A model problem with a message that tells the user what to do."""


def current_model() -> str:
    if settings.llm_provider == "openai":
        return settings.llm_api_model or "not configured"
    return kv_get("model") or settings.ollama_model


async def status() -> dict:
    """Report whether the model can answer right now."""
    model = current_model()
    if settings.llm_provider == "openai":
        ready = bool(settings.llm_api_key and settings.llm_api_base_url and settings.llm_api_model)
        return {"provider": "openai", "model": model, "models": [model], "ready": ready,
                "detail": "API configured" if ready else "Set LLM_API_KEY, LLM_API_BASE_URL and LLM_API_MODEL"}
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            response.raise_for_status()
            models = [m["name"] for m in response.json().get("models", [])]
    except (httpx.HTTPError, ValueError):
        return {"provider": "ollama", "model": model, "models": [], "ready": False,
                "detail": "Ollama is not running"}
    ready = model in models or f"{model}:latest" in models
    return {"provider": "ollama", "model": model, "models": models, "ready": ready,
            "detail": "Ready" if ready else f"Run: ollama pull {model}"}


async def stream(messages: list[dict]) -> AsyncIterator[str]:
    source = _stream_api if settings.llm_provider == "openai" else _stream_ollama
    try:
        async for token in source(messages):
            yield token
    except httpx.ConnectError as exc:
        where = "the AI API" if settings.llm_provider == "openai" else "Ollama"
        raise LLMError(f"Could not connect to {where}. Start it, then try again.") from exc
    except httpx.TimeoutException as exc:
        raise LLMError("The AI model took too long to respond. Please try again.") from exc
    except httpx.HTTPError as exc:
        raise LLMError("The connection to the AI model was interrupted.") from exc


async def _stream_ollama(messages: list[dict]) -> AsyncIterator[str]:
    model = current_model()
    body = {
        "model": model, "messages": messages, "stream": True, "keep_alive": "30m",
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 800},
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        async with client.stream("POST", f"{settings.ollama_base_url}/api/chat", json=body) as r:
            if r.status_code == 404:
                raise LLMError(f"The model is not installed. Run: ollama pull {model}")
            if r.status_code >= 400:
                raise LLMError(f"Ollama returned an error (HTTP {r.status_code}).")
            async for line in r.aiter_lines():
                if not line:
                    continue
                data = json.loads(line)
                if data.get("error"):
                    raise LLMError(f"Ollama error: {data['error']}")
                if token := data.get("message", {}).get("content"):
                    yield token


async def _stream_api(messages: list[dict]) -> AsyncIterator[str]:
    if not (settings.llm_api_key and settings.llm_api_base_url and settings.llm_api_model):
        raise LLMError("Set LLM_API_KEY, LLM_API_BASE_URL and LLM_API_MODEL in backend/.env.")
    url = f"{settings.llm_api_base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    body = {"model": settings.llm_api_model, "messages": messages, "stream": True}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        async with client.stream("POST", url, json=body, headers=headers) as r:
            if r.status_code >= 400:
                raise LLMError(f"The AI API returned an error (HTTP {r.status_code}).")
            async for line in r.aiter_lines():
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    return
                choices = json.loads(payload).get("choices") or [{}]
                if token := choices[0].get("delta", {}).get("content"):
                    yield token
