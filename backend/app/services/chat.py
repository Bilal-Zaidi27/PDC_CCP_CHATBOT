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
        "general_model": llm.current_model(general=True),
        "top_k": db.kv_get("top_k", settings.top_k),
        "min_similarity": db.kv_get("min_similarity", settings.min_similarity),
        "general_answers": db.kv_get("general_answers", settings.general_answers),
    }


def event(kind: str, **data) -> str:
    return json.dumps({"type": kind, **data}, ensure_ascii=False) + "\n"


async def answer(question: str, conversation_id: str | None) -> AsyncIterator[str]:
    """Yield one JSON object per line: start, sources, token..., then done or error.

    Documents always come first. If they do not cover the question, the answer comes
    from the model's general knowledge and is marked "general". When general answers
    are turned off, the answer is the fallback message instead.
    """
    conversation_id = conversation_id or uuid.uuid4().hex
    yield event("start", conversation_id=conversation_id)

    text, hits, general, failed = "", [], False, False
    try:
        history = db.get_messages(conversation_id)
        prefs = preferences()
        query = prompt.search_query(question, history)
        hits = await run_in_threadpool(
            store.search, query, prefs["top_k"], prefs["min_similarity"]
        )
        if not hits and any(d["status"] == "processing" for d in db.list_documents()):
            raise llm.LLMError("Your documents are still being processed. Try again in a moment.")
        if hits:
            # Search takes milliseconds, so the sources appear before the answer.
            yield event("sources", sources=prompt.source_list(hits))
            held = ""  # Tokens wait here while the answer may still be the fallback.
            async for token in llm.stream(prompt.build_messages(question, hits, history)):
                text += token
                held += token
                if not prompt.may_be_fallback(text) and not prompt.is_fallback(text):
                    yield event("token", text=held)
                    held = ""
        if not hits or prompt.is_fallback(text):
            text, hits = "", []
            if prefs["general_answers"]:
                general = True
                yield event("general")
                async for token in llm.stream(
                    prompt.build_general_messages(question, history), general=True
                ):
                    text += token
                    yield event("token", text=token)
            else:
                text = FALLBACK_MESSAGE
    except llm.LLMError as exc:
        failed = True
        yield event("error", message=str(exc))
    finally:
        # Also runs when the user presses Stop, which keeps the partial answer.
        if text and not failed:
            final, sources = prompt.finalize(text, hits)
            db.save_exchange(conversation_id, question, final, sources, general)
    if not failed:
        if not text:
            yield event("error", message="The AI model returned an empty answer. Please try again.")
        else:
            yield event("done", answer=final, sources=sources, general=general)
