from __future__ import annotations

import io
import logging
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pypdf import PdfReader

from app.services.embeddings import EmbeddingService
from app.services.text import chunk_text, tokenize

logger = logging.getLogger(__name__)


def extract_text(filename: str, content: bytes, max_pdf_pages: int = 200) -> str:
    """Extract UTF-8 text from uploaded PDF, TXT, or Markdown content."""
    suffix = Path(filename).suffix.casefold()
    if suffix == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(content))
            if len(reader.pages) > max_pdf_pages:
                raise HTTPException(
                    status_code=400,
                    detail=f"PDFs are limited to {max_pdf_pages} pages.",
                )
            text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail="I could not read this PDF. Check that it is valid and unlocked.",
            ) from exc
        if len(text.strip()) < 20:
            raise HTTPException(
                status_code=400,
                detail="This PDF has no extractable text. Scanned PDFs need OCR, which is not included yet.",
            )
        return text

    if suffix in {".txt", ".md", ".markdown"}:
        try:
            return content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=400,
                detail="Text files must use UTF-8 encoding.",
            ) from exc

    raise HTTPException(status_code=400, detail="Upload a PDF, TXT, or Markdown file.")


def build_chunks(
    text: str,
    filename: str,
    embedding_service: EmbeddingService | None = None,
    *,
    chunk_size: int = 1100,
    chunk_overlap: int = 160,
    with_embeddings: bool = True,
) -> list[dict[str, Any]]:
    """Split text into indexed chunks and optionally compute local embeddings."""
    chunks: list[dict[str, Any]] = [
        {
            "number": i + 1,
            "text": chunk,
            "terms": tokenize(chunk),
            "name": filename,
        }
        for i, chunk in enumerate(
            chunk_text(text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        )
    ]
    if with_embeddings and chunks and embedding_service is not None:
        try:
            vectors = embedding_service.embed_texts(
                [f"passage: {chunk['text']}" for chunk in chunks]
            )
            for chunk, vector in zip(chunks, vectors):
                chunk["embedding"] = vector
        except Exception as exc:
            embedding_service.state = "unavailable"
            logger.warning(
                "Local embeddings unavailable; using lexical retrieval: %s",
                type(exc).__name__,
            )
    return chunks
