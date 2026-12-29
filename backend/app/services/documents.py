"""Document intake: validate, deduplicate, then process in the background."""
import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.core import database as db
from app.core.config import settings
from app.rag import pdf, store

log = logging.getLogger("securemind")
# One worker: embedding is CPU heavy, so files are processed one after another.
_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ingest")


def file_path(doc_id: str) -> Path:
    return settings.upload_dir / f"{doc_id}.pdf"


def add(name: str, data: bytes) -> dict:
    """Save a PDF and queue it. Identical content is recognised by its hash."""
    name = Path(name.replace("\\", "/")).name or "document.pdf"
    if not data.startswith(b"%PDF-"):
        return {"name": name, "result": "rejected", "detail": "This is not a PDF file."}
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        return {"name": name, "result": "rejected",
                "detail": f"The file is larger than {settings.max_upload_mb} MB."}

    doc_id = hashlib.sha256(data).hexdigest()[:32]
    existing = db.get_document(doc_id)
    if existing and existing["status"] != "failed":
        return {"id": doc_id, "name": name, "result": "duplicate",
                "detail": f"Already uploaded as {existing['name']}."}

    file_path(doc_id).write_bytes(data)
    db.save_document(doc_id, name, len(data))
    _worker.submit(process, doc_id, name)
    return {"id": doc_id, "name": name, "result": "accepted", "detail": "Processing started."}


def process(doc_id: str, name: str) -> None:
    try:
        pages = pdf.extract_pages(file_path(doc_id))
        chunks = pdf.chunk_pages(pages)
        if not chunks:
            raise pdf.PDFError("The PDF has too little text to use.")
        store.delete_chunks(doc_id)
        store.add_chunks(doc_id, name, chunks)
        db.finish_document(doc_id, "ready", pages=len(pages), chunks=len(chunks))
    except pdf.PDFError as exc:
        db.finish_document(doc_id, "failed", error=str(exc))
    except Exception:
        log.exception("Processing failed for %s", doc_id)
        db.finish_document(doc_id, "failed", error="Processing failed. See the backend log.")


def remove(doc_id: str) -> None:
    store.delete_chunks(doc_id)
    file_path(doc_id).unlink(missing_ok=True)
    db.delete_document(doc_id)


def startup_sync() -> None:
    """Resume interrupted files and load new PDFs from the knowledge_base folder."""
    for doc in db.list_documents():
        if doc["status"] == "processing":
            _worker.submit(process, doc["id"], doc["name"])
    seen = set(db.kv_get("loaded_files", []))
    for path in sorted(settings.knowledge_base_dir.glob("*.pdf")):
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        # Remembered, so a document deleted in the app does not come back.
        if digest not in seen:
            add(path.name, data)
            seen.add(digest)
    db.kv_set("loaded_files", sorted(seen))
