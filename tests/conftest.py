import os
import sys
import tempfile
import time
from pathlib import Path

# Tests use their own empty data folder and never touch the real app data.
_tmp = Path(tempfile.mkdtemp(prefix="securemind-tests-"))
os.environ.update(
    DATA_DIR=str(_tmp / "data"),
    KNOWLEDGE_BASE_DIR=str(_tmp / "kb"),
    LLM_PROVIDER="ollama",
    OLLAMA_BASE_URL="http://127.0.0.1:9",  # nothing listens here
    OLLAMA_MODEL="test-model",
    MIN_SIMILARITY="0.35",
)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pymupdf
import pytest
from fastapi.testclient import TestClient


def make_pdf(*pages: str, **save_options) -> bytes:
    pdf = pymupdf.open()
    for text in pages:
        page = pdf.new_page()
        page.insert_textbox(pymupdf.Rect(50, 50, 550, 750), text, fontsize=11)
    return pdf.tobytes(**save_options)


VPN = ("A Virtual Private Network (VPN) creates an encrypted tunnel over the internet. "
       "The client encrypts packets and the VPN server decrypts them.")
RSA = ("RSA is an asymmetric encryption algorithm. The public key encrypts a message and "
       "the private key decrypts it. Its security depends on factoring large numbers.")


@pytest.fixture(scope="session")
def client():
    from app.main import app
    from app.rag import store

    # The first load after installing can take over a minute, so finish it here
    # instead of letting it use up the time limit of the first upload test.
    store.embed(["warm up"])
    with TestClient(app) as c:
        yield c


def upload(client, *files):
    return client.post(
        "/api/documents", files=[("files", (n, d, "application/pdf")) for n, d in files]
    ).json()


def wait_until_processed(client, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        docs = client.get("/api/documents").json()
        if all(d["status"] != "processing" for d in docs):
            return {d["id"]: d for d in docs}
        time.sleep(0.1)
    raise AssertionError("processing did not finish")


@pytest.fixture
def notes(client):
    """A processed two-page document, removed again after the test."""
    result = upload(client, ("notes.pdf", make_pdf(VPN, RSA)))[0]
    doc = wait_until_processed(client)[result["id"]]
    yield doc
    client.delete(f"/api/documents/{doc['id']}")
