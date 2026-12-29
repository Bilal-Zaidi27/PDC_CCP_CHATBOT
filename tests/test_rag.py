"""PDF extraction, chunking, prompt building and citation rules."""
import pytest
from conftest import RSA, VPN, make_pdf

from app.core.config import FALLBACK_MESSAGE
from app.rag import pdf, prompt

HITS = [
    {"document": "a.pdf", "page": 3, "text": "AES uses 128-bit blocks.", "score": 0.8},
    {"document": "b.pdf", "page": 7, "text": "DES uses 64-bit blocks.", "score": 0.6},
]


def write(tmp_path, data):
    path = tmp_path / "x.pdf"
    path.write_bytes(data)
    return path


def test_extracts_text_page_by_page(tmp_path):
    pages = pdf.extract_pages(write(tmp_path, make_pdf(VPN, "", RSA)))
    assert len(pages) == 3
    assert "encrypted tunnel" in pages[0] and pages[1] == "" and "RSA" in pages[2]


def test_ligatures_are_split():
    assert pdf.clean("Di\ufb00erence, \ufb01rewall") == "Difference, firewall"


@pytest.mark.parametrize("data, message", [
    (make_pdf(""), "scanned"),
    (b"%PDF-1.7 broken", "could not be read|scanned"),
    (make_pdf(VPN, encryption=4, user_pw="x", owner_pw="y"), "password"),
])
def test_unusable_pdfs_give_a_clear_error(tmp_path, data, message):
    with pytest.raises(pdf.PDFError, match=message):
        pdf.extract_pages(write(tmp_path, data))


def test_chunks_overlap_and_keep_page_numbers():
    long_page = " ".join(f"word{i}" for i in range(400))
    chunks = pdf.chunk_pages([VPN, long_page])
    assert chunks[0]["page"] == 1
    second = [c["text"] for c in chunks if c["page"] == 2]
    assert len(second) > 1 and all(len(t) <= 900 for t in second)
    assert second[0].split()[-1] in second[1].split()


def test_prompt_contains_numbered_context():
    messages = prompt.build_messages("AES or DES?", HITS, [])
    assert "[1] (a.pdf, page 3)" in messages[-1]["content"]
    assert FALLBACK_MESSAGE in messages[0]["content"]


def test_only_real_citations_survive():
    answer, sources = prompt.finalize("AES is newer [1]. Proof [9]. Both [1, 2, 5].", HITS)
    assert answer == "AES is newer [1]. Proof . Both [1][2]."
    assert [s["cited"] for s in sources] == [True, True]
    assert sources[0]["snippet"] == HITS[0]["text"]


def test_fallback_answer_has_no_sources():
    answer, sources = prompt.finalize(FALLBACK_MESSAGE + " However, I think...", HITS)
    assert (answer, sources) == (FALLBACK_MESSAGE, [])


def test_follow_up_uses_previous_question():
    history = [{"role": "user", "content": "What is IPSec?"}, {"role": "assistant", "content": "..."}]
    assert prompt.search_query("How does it work?", history).startswith("What is IPSec?")
    assert prompt.search_query("Define a firewall", history) == "Define a firewall"
