"""Embeddings (Sentence Transformers) and vector search (ChromaDB)."""
import threading
from functools import lru_cache

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings

RELATIVE_CUTOFF = 0.7
_lock = threading.Lock()


@lru_cache
def _load_embedder():
    # Imported here because loading PyTorch takes a few seconds.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model, device="cpu")


def embed(texts: list[str]) -> list[list[float]]:
    with _lock:
        model = _load_embedder()
        return model.encode(
            texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False
        ).tolist()


@lru_cache
def collection():
    client = chromadb.PersistentClient(
        path=str(settings.data_dir / "chroma"),
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    return client.get_or_create_collection(
        "knowledge", embedding_function=None, metadata={"hnsw:space": "cosine"}
    )


def add_chunks(doc_id: str, name: str, chunks: list[dict]) -> None:
    for start in range(0, len(chunks), 128):
        batch = chunks[start : start + 128]
        collection().upsert(
            ids=[f"{doc_id}:{start + i}" for i in range(len(batch))],
            documents=[c["text"] for c in batch],
            embeddings=embed([f"{c['heading']}\n{c['text']}" for c in batch]),
            metadatas=[
                {"document_id": doc_id, "document": name, "page": c["page"]} for c in batch
            ],
        )


def delete_chunks(doc_id: str) -> None:
    collection().delete(where={"document_id": doc_id})


def search(query: str, top_k: int, min_similarity: float) -> list[dict]:
    """Return the most similar chunks, best first.

    A chunk is dropped if it is below min_similarity, or far weaker than the best
    match. Fewer, stronger passages give a clearer and faster answer.
    """
    if collection().count() == 0:
        return []
    found = collection().query(query_embeddings=embed([query]), n_results=top_k)
    cutoff = max(min_similarity, RELATIVE_CUTOFF * (1 - found["distances"][0][0]))
    hits = []
    for text, meta, distance in zip(
        found["documents"][0], found["metadatas"][0], found["distances"][0]
    ):
        similarity = 1 - distance
        if similarity >= cutoff:
            hits.append({**meta, "text": text, "score": round(similarity, 3)})
    return hits
