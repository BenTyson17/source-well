from __future__ import annotations

import asyncio
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.config import Settings
from app.dependencies import (
    get_embedding_service,
    get_session_id,
    get_session_store,
    get_settings,
)
from app.schemas import (
    DocumentListResponse,
    DocumentSummary,
    OkResponse,
    UploadDocumentResponse,
)
from app.services.documents import build_chunks, extract_text
from app.services.embeddings import EmbeddingService
from app.stores.session_store import SessionStore

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    session_id: str = Depends(get_session_id),
    session_store: SessionStore = Depends(get_session_store),
) -> DocumentListResponse:
    try:
        docs = await asyncio.to_thread(session_store.ensure_library_loaded, session_id)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="The local ChromaDB store is unavailable.",
        ) from exc
    return DocumentListResponse(
        documents=[
            DocumentSummary(
                id=doc["id"],
                name=doc["name"],
                chunks=len(doc["chunks"]),
                characters=doc.get("characters", len(doc["text"])),
            )
            for doc in docs
        ]
    )


@router.post("", status_code=201, response_model=UploadDocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id),
    settings: Settings = Depends(get_settings),
    session_store: SessionStore = Depends(get_session_store),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> UploadDocumentResponse:
    try:
        await asyncio.to_thread(session_store.ensure_library_loaded, session_id)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="The local ChromaDB store is unavailable.",
        ) from exc

    filename = Path(file.filename or "").name
    content = await file.read(settings.max_upload_bytes + 1)
    await file.close()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Each file must be 8 MB or smaller.")

    text = extract_text(filename, content, max_pdf_pages=settings.max_pdf_pages)
    if not text.strip():
        raise HTTPException(status_code=400, detail="The file is empty.")

    chunks = await asyncio.to_thread(
        build_chunks,
        text,
        filename,
        embedding_service,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    document = {
        "id": secrets.token_urlsafe(10),
        "name": filename[:180],
        "text": text,
        "characters": len(text),
        "chunks": chunks,
    }
    for chunk in chunks:
        chunk["vector_id"] = f"{document['id']}:{chunk['number']}"

    try:
        await asyncio.to_thread(session_store.add_document, session_id, document)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not persist this document's vectors in local ChromaDB. Check the embedding model and storage path, then try again.",
        ) from exc

    return UploadDocumentResponse(
        document=DocumentSummary(
            id=document["id"],
            name=document["name"],
            chunks=len(chunks),
            characters=len(text),
        )
    )


@router.delete("/{document_id}", response_model=OkResponse)
async def delete_document(
    document_id: str,
    session_id: str = Depends(get_session_id),
    session_store: SessionStore = Depends(get_session_store),
) -> OkResponse:
    try:
        await asyncio.to_thread(session_store.ensure_library_loaded, session_id)
        removed = await asyncio.to_thread(
            session_store.remove_document,
            session_id,
            document_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not delete the document from local ChromaDB.",
        ) from exc
    if not removed:
        raise HTTPException(status_code=404, detail="Document not found.")
    return OkResponse(ok=True)
