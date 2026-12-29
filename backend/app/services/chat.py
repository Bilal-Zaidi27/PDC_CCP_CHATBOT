"""The RAG pipeline: retrieve, ask the model, stream the answer, save it."""
import json
import uuid
from collections.abc import AsyncIterator

from starlette.concurrency import run_in_threadpool

from app.core import database as db
from app.core.config import FALLBACK_MESSAGE, settings
from app.rag import prompt, store
from app.services import llm


def preferences() -> dict:
    return {
        "model": llm.current_model(),
        "top_k": db.kv_get("top_k", settings.top_k),
        "min_similarity": db.kv_get("min_similarity", settings.min_similarity),
    }


def event(kind: str, **data) -> str:
    return json.dumps({"type": kind, **data}, ensure_ascii=False) + "\n"


async def answer(question: str, conversation_id: str | None) -> AsyncIterator[str]:
    """Yield one JSON object per line: start, token..., then done or error."""
    conversation_id = conversation_id or uuid.uuid4().hex
    yield event("start", conversation_id=conversation_id)

    text, hits, failed = "", [], False
    try:
        history = db.get_messages(conversation_id)
        prefs = preferences()
        query = prompt.search_query(question, history)
        hits = await run_in_threadpool(
            store.search, query, prefs["top_k"], prefs["min_similarity"]
        )
        if hits:
            async for token in llm.stream(prompt.build_messages(question, hits, history)):
                text += token
                yield event("token", text=token)
        elif any(d["status"] == "processing" for d in db.list_documents()):
            raise llm.LLMError("Your documents are still being processed. Try again in a moment.")
        else:
            # Nothing relevant was retrieved, so the model is never asked to guess.
            text = FALLBACK_MESSAGE
    except llm.LLMError as exc:
        failed = True
        yield event("error", message=str(exc))
    finally:
        # Also runs when the user presses Stop, which keeps the partial answer.
        if text and not failed:
            final, sources = prompt.finalize(text, hits)
            db.save_exchange(conversation_id, question, final, sources)
    if not failed:
        if not text:
            yield event("error", message="The AI model returned an empty answer. Please try again.")
        else:
            yield event("done", answer=final, sources=sources)
