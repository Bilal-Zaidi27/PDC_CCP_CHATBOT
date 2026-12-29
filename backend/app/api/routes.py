"""HTTP endpoints."""
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.core import database as db
from app.core.config import settings
from app.models.schemas import ChatRequest, PreferencesUpdate
from app.services import chat, documents, llm

router = APIRouter(prefix="/api")


@router.get("/health", tags=["system"])
async def health():
    return {"status": "ok"}


@router.get("/stats", tags=["system"])
async def stats():
    docs = db.list_documents()
    ready = [d for d in docs if d["status"] == "ready"]
    if any(d["status"] == "processing" for d in docs):
        state = "processing"
    else:
        state = "ready" if ready else "empty"
    return {
        "documents": len(docs),
        "ready_documents": len(ready),
        "chunks": sum(d["chunks"] for d in ready),
        "questions": db.kv_get("questions_asked", 0),
        "knowledge_base": state,
        "embedding_model": settings.embedding_model.split("/")[-1],
        "llm": await llm.status(),
    }


@router.get("/documents", tags=["documents"])
async def list_documents():
    return db.list_documents()


@router.post("/documents", tags=["documents"])
async def upload_documents(files: list[UploadFile] = File(...)):
    limit = settings.max_upload_mb * 1024 * 1024
    results = []
    for file in files:
        data = await file.read(limit + 1)  # one extra byte reveals an oversized file
        results.append(await run_in_threadpool(documents.add, file.filename or "", data))
    return results


@router.delete("/documents/{doc_id}", status_code=204, tags=["documents"])
async def delete_document(doc_id: str):
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    if doc["status"] == "processing":
        raise HTTPException(409, "Wait until processing finishes, then delete it.")
    await run_in_threadpool(documents.remove, doc_id)


@router.post("/chat", tags=["chat"])
async def ask(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(422, "The question is empty.")
    return StreamingResponse(
        chat.answer(question, request.conversation_id), media_type="application/x-ndjson"
    )


@router.get("/conversations", tags=["chat"])
async def list_conversations():
    return db.list_conversations()


@router.get("/conversations/{conversation_id}", tags=["chat"])
async def get_conversation(conversation_id: str):
    messages = db.get_messages(conversation_id)
    if not messages:
        raise HTTPException(404, "Conversation not found.")
    return {"id": conversation_id, "messages": messages}


@router.delete("/conversations/{conversation_id}", status_code=204, tags=["chat"])
async def delete_conversation(conversation_id: str):
    if not db.delete_conversation(conversation_id):
        raise HTTPException(404, "Conversation not found.")


@router.get("/settings", tags=["system"])
async def get_settings():
    return chat.preferences()


@router.put("/settings", tags=["system"])
async def update_settings(update: PreferencesUpdate):
    for key, value in update.model_dump(exclude_none=True).items():
        db.kv_set(key, value)
    return chat.preferences()
