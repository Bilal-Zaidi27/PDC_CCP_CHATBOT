"""Streaming clients for Ollama and for OpenAI-compatible APIs."""
import json
from collections.abc import AsyncIterator

import httpx

from app.core.config import settings
from app.core.database import kv_get

KEEP_ALIVE = "2h"  # Loading the model again would delay the next answer.
NUM_CTX = 4096
TIMEOUT = httpx.Timeout(300, connect=5)


class LLMError(RuntimeError):
    """A model problem with a message that tells the user what to do."""


def current_model(general: bool = False) -> str:
    """Documents use a small, fast model. Other topics use one that knows more facts."""
    if settings.llm_provider == "openai":
        return settings.llm_api_model or "not configured"
    if general:
        return kv_get("general_model") or settings.ollama_general_model
    return kv_get("model") or settings.ollama_model


async def status() -> dict:
    """Report whether the model can answer right now."""
    model, general = current_model(), current_model(general=True)
    if settings.llm_provider == "openai":
        ready = bool(settings.llm_api_key and settings.llm_api_base_url and settings.llm_api_model)
        return {"provider": "openai", "model": model, "general_model": general, "models": [model], "ready": ready,
                "detail": "API configured" if ready else "Set LLM_API_KEY, LLM_API_BASE_URL and LLM_API_MODEL"}
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            response.raise_for_status()
            models = [m["name"] for m in response.json().get("models", [])]
    except (httpx.HTTPError, ValueError):
        return {"provider": "ollama", "model": model, "general_model": general, "models": [], "ready": False,
                "detail": "Ollama is not running"}
    missing = [m for m in (model, general) if m not in models and f"{m}:latest" not in models]
    return {"provider": "ollama", "model": model, "general_model": general, "models": models,
            "ready": not missing,
            "detail": f"Run: ollama pull {missing[0]}" if missing else "Ready"}


def warm_up(system_prompt: str, general: bool = False) -> None:
    """Load the model and let it read the system prompt before the first question."""
    if settings.llm_provider != "ollama":
        return
    body = {
        "model": current_model(general), "stream": False, "keep_alive": KEEP_ALIVE,
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": "Hi"}],
        "options": {"num_ctx": NUM_CTX, "num_predict": 1},
    }
    try:
        httpx.post(f"{settings.ollama_base_url}/api/chat", json=body, timeout=120)
    except httpx.HTTPError:
        pass  # Only a speed-up. A real question reports the problem to the user.


async def stream(messages: list[dict], general: bool = False) -> AsyncIterator[str]:
    if settings.llm_provider == "openai":
        source = _stream_api(messages)
    else:
        source = _stream_ollama(messages, current_model(general))
    try:
        async for token in source:
            yield token
    except httpx.ConnectError as exc:
        where = "the AI API" if settings.llm_provider == "openai" else "Ollama"
        raise LLMError(f"Could not connect to {where}. Start it, then try again.") from exc
    except httpx.TimeoutException as exc:
        raise LLMError("The AI model took too long to respond. Please try again.") from exc
    except httpx.HTTPError as exc:
        raise LLMError("The connection to the AI model was interrupted.") from exc


async def _stream_ollama(messages: list[dict], model: str) -> AsyncIterator[str]:
    body = {
        "model": model, "messages": messages, "stream": True, "keep_alive": KEEP_ALIVE,
        "options": {"temperature": 0, "num_ctx": NUM_CTX, "num_predict": 800},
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
