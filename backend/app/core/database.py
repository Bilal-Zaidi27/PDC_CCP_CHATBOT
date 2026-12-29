"""SQLite storage for document records, chat history and preferences."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from app.core.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, size INTEGER NOT NULL,
    pages INTEGER DEFAULT 0, chunks INTEGER DEFAULT 0,
    status TEXT NOT NULL, error TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL, content TEXT NOT NULL,
    sources TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL,
    general INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect():
    conn = sqlite3.connect(settings.data_dir / "securemind.db", timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db() -> None:
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript(SCHEMA)
        # Databases from the first version do not have this column yet.
        columns = {row["name"] for row in db.execute("PRAGMA table_info(messages)")}
        if "general" not in columns:
            db.execute("ALTER TABLE messages ADD COLUMN general INTEGER NOT NULL DEFAULT 0")


# --- key/value preferences and counters ---

def kv_get(key: str, default=None):
    with connect() as db:
        row = db.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default


def kv_set(key: str, value) -> None:
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO kv VALUES (?, ?)", (key, json.dumps(value)))


# --- documents ---

def list_documents() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM documents ORDER BY created_at DESC, name")
        return [dict(r) for r in rows]


def get_document(doc_id: str) -> dict | None:
    with connect() as db:
        row = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return dict(row) if row else None


def save_document(doc_id: str, name: str, size: int) -> None:
    with connect() as db:
        db.execute(
            "INSERT OR REPLACE INTO documents (id, name, size, status, created_at) "
            "VALUES (?, ?, ?, 'processing', ?)",
            (doc_id, name, size, now()),
        )


def finish_document(doc_id: str, status: str, pages=0, chunks=0, error=None) -> None:
    with connect() as db:
        db.execute(
            "UPDATE documents SET status = ?, pages = ?, chunks = ?, error = ? WHERE id = ?",
            (status, pages, chunks, error, doc_id),
        )


def delete_document(doc_id: str) -> None:
    with connect() as db:
        db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))


# --- conversations ---

def list_conversations() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM conversations ORDER BY updated_at DESC")
        return [dict(r) for r in rows]


def get_messages(conversation_id: str) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            "SELECT role, content, sources, general, created_at FROM messages "
            "WHERE conversation_id = ? ORDER BY id", (conversation_id,)
        ).fetchall()
    return [
        {**dict(r), "sources": json.loads(r["sources"]), "general": bool(r["general"])}
        for r in rows
    ]


def save_exchange(
    conversation_id: str, question: str, answer: str, sources: list, general: bool = False
) -> None:
    title = question if len(question) <= 60 else question[:57] + "..."
    with connect() as db:
        db.execute(
            "INSERT INTO conversations VALUES (?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET updated_at = excluded.updated_at",
            (conversation_id, title, now()),
        )
        db.executemany(
            "INSERT INTO messages (conversation_id, role, content, sources, general, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [
                (conversation_id, "user", question, "[]", 0, now()),
                (conversation_id, "assistant", answer, json.dumps(sources), int(general), now()),
            ],
        )
        # Kept as a counter so clearing a chat does not lower the dashboard total.
        db.execute(
            "INSERT INTO kv VALUES ('questions_asked', '1') "
            "ON CONFLICT(key) DO UPDATE SET value = CAST(value AS INTEGER) + 1"
        )


def delete_conversation(conversation_id: str) -> bool:
    with connect() as db:
        cur = db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return cur.rowcount > 0
