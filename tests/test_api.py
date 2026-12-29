"""The HTTP API with real embeddings and ChromaDB. Only the LLM is replaced."""
import json

import pytest
from conftest import VPN, make_pdf, upload, wait_until_processed

from app.core import database as db
from app.core.config import FALLBACK_MESSAGE, settings
from app.services import llm


@pytest.fixture
def fake_llm(monkeypatch):
    prompts = []

    async def stream(messages, general=False):
        prompts.append(messages)
        for token in ["A VPN makes ", "a tunnel [1]", " [8]."]:
            yield token

    monkeypatch.setattr(llm, "stream", stream)
    return prompts


def ask(client, question, conversation_id=None):
    response = client.post(
        "/api/chat", json={"question": question, "conversation_id": conversation_id}
    )
    assert response.status_code == 200
    return [json.loads(line) for line in response.text.splitlines()]


def test_upload_process_and_delete(client):
    result = upload(client, ("a.pdf", make_pdf(VPN)), ("b.pdf", make_pdf("Firewall rules. " * 9)))
    assert [r["result"] for r in result] == ["accepted", "accepted"]
    docs = wait_until_processed(client)
    assert all(docs[r["id"]]["status"] == "ready" for r in result)
    assert client.get("/api/stats").json()["chunks"] == 2
    for r in result:
        assert client.delete(f"/api/documents/{r['id']}").status_code == 204
        assert not (settings.upload_dir / f"{r['id']}.pdf").exists()
    stats = client.get("/api/stats").json()
    assert (stats["documents"], stats["chunks"], stats["knowledge_base"]) == (0, 0, "empty")


def test_duplicates_and_bad_files(client, notes):
    data = (settings.upload_dir / f"{notes['id']}.pdf").read_bytes()
    result = upload(client, ("copy.pdf", data), ("fake.pdf", b"hello"))
    assert [r["result"] for r in result] == ["duplicate", "rejected"]
    assert len(client.get("/api/documents").json()) == 1


def test_scanned_pdf_is_reported_as_failed(client):
    doc_id = upload(client, ("scan.pdf", make_pdf("")))[0]["id"]
    doc = wait_until_processed(client)[doc_id]
    assert doc["status"] == "failed" and "scanned" in doc["error"]
    client.delete(f"/api/documents/{doc_id}")


def test_answer_has_real_sources_and_is_saved(client, notes, fake_llm):
    before = client.get("/api/stats").json()["questions"]
    events = ask(client, "How does a VPN work?")
    done = events[-1]
    assert [e["type"] for e in events] == ["start", "sources", "token", "token", "token", "done"]
    assert done["answer"] == "A VPN makes a tunnel [1] ."
    source = done["sources"][0]
    assert (source["document"], source["page"], source["cited"]) == ("notes.pdf", 1, True)
    assert "encrypted tunnel" in source["snippet"]
    assert "encrypted tunnel" in fake_llm[0][-1]["content"]

    chat_id = events[0]["conversation_id"]
    saved = client.get(f"/api/conversations/{chat_id}").json()["messages"]
    assert [m["role"] for m in saved] == ["user", "assistant"]
    assert saved[1]["sources"] == done["sources"]

    ask(client, "Give an example of it", chat_id)
    assert len(client.get(f"/api/conversations/{chat_id}").json()["messages"]) == 4
    assert client.delete(f"/api/conversations/{chat_id}").status_code == 204
    assert client.get(f"/api/conversations/{chat_id}").status_code == 404
    assert client.get("/api/stats").json()["questions"] == before + 2


def test_retrieval_finds_the_right_page(client, notes, fake_llm):
    done = ask(client, "Explain RSA public and private keys")[-1]
    assert done["sources"][0]["page"] == 2


def test_documents_only_mode_never_asks_the_model_to_guess(client, notes, fake_llm):
    client.put("/api/settings", json={"general_answers": False})
    done = ask(client, "What is the best recipe for chocolate cake?")[-1]
    assert (done["answer"], done["sources"]) == (FALLBACK_MESSAGE, [])
    assert fake_llm == []
    client.put("/api/settings", json={"general_answers": True})


def test_other_topics_get_a_labelled_general_answer(client, notes, fake_llm):
    events = ask(client, "What is the best recipe for chocolate cake?")
    assert events[1]["type"] == "general"
    assert (events[-1]["general"], events[-1]["sources"]) == (True, [])
    assert "[" not in events[-1]["answer"]
    assert "encrypted tunnel" not in str(fake_llm)
    saved = client.get(f"/api/conversations/{events[0]['conversation_id']}").json()["messages"]
    assert saved[1]["general"] is True


def test_general_answer_when_passages_do_not_help(client, notes, monkeypatch):
    replies = iter([FALLBACK_MESSAGE, "In 1996 a project began."])

    async def stream(messages, general=False):
        for word in next(replies).split(" "):
            yield word + " "

    monkeypatch.setattr(llm, "stream", stream)
    events = ask(client, "Who invented the VPN?")
    shown = "".join(e["text"] for e in events if e["type"] == "token")
    assert shown.strip() == events[-1]["answer"] == "In 1996 a project began."
    assert events[-1]["general"] is True and events[-1]["sources"] == []


def test_question_during_processing_asks_the_user_to_wait(client, fake_llm):
    db.save_document("pending", "big.pdf", 1)
    events = ask(client, "How does a VPN work?")
    db.delete_document("pending")
    assert events[-1]["type"] == "error" and "still being processed" in events[-1]["message"]


def test_model_error_is_reported_and_not_saved(client, notes, monkeypatch):
    monkeypatch.setattr(settings, "ollama_base_url", "http://127.0.0.1:9")
    events = ask(client, "How does a VPN work?")
    assert events[-1]["type"] == "error" and "Ollama" in events[-1]["message"]
    chat_id = events[0]["conversation_id"]
    assert client.get(f"/api/conversations/{chat_id}").status_code == 404


def test_settings_and_validation(client):
    assert client.put("/api/settings", json={"top_k": 3}).json()["top_k"] == 3
    assert client.put("/api/settings", json={"top_k": 99}).status_code == 422
    assert client.post("/api/chat", json={"question": "   "}).status_code == 422
    client.put("/api/settings", json={"top_k": 4})


def test_cors_allows_only_the_frontend(client):
    def allowed(origin):
        return client.get("/api/health", headers={"Origin": origin}).headers.get(
            "access-control-allow-origin")
    assert allowed("http://localhost:5173") == "http://localhost:5173"
    assert allowed("http://evil.example") is None
