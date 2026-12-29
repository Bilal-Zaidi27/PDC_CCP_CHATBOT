"""PDF text extraction and chunking."""
import re
from pathlib import Path

import pymupdf
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings


# Many PDFs store "ff" or "fi" as one joined character, which harms matching.
LIGATURES = str.maketrans({
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl",
    "\x00": None, "\u00ad": None,
})


class PDFError(ValueError):
    """A problem with the PDF that the user can understand and act on."""


def extract_pages(path: Path) -> list[str]:
    """Return the text of each page, in order. Blank pages are empty strings."""
    try:
        with pymupdf.open(path, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise PDFError("This PDF is password protected.")
            pages = [clean(page.get_text("text", sort=True)) for page in pdf]
    except PDFError:
        raise
    except Exception as exc:
        raise PDFError("This file could not be read as a PDF.") from exc
    if not any(pages):
        raise PDFError("No selectable text found. This looks like a scanned PDF.")
    return pages


def clean(text: str) -> str:
    text = text.translate(LIGATURES)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def chunk_pages(pages: list[str]) -> list[dict]:
    """Split page by page, so every chunk has one exact page number to cite.

    The first line of the page, usually its title, is kept with each chunk. It is
    added when embedding, so later chunks still match the topic of their page.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return [
        {"text": piece, "page": number, "heading": text.split("\n", 1)[0][:100]}
        for number, text in enumerate(pages, start=1)
        for piece in splitter.split_text(text)
        if len(piece) >= 20
    ]
