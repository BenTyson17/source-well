from __future__ import annotations

from fastapi import APIRouter, Depends

from app.config import Settings
from app.dependencies import get_embedding_service, get_session_store, get_settings
from app.schemas import HealthResponse, StatusResponse
from app.services.embeddings import EmbeddingService
from app.stores.session_store import SessionStore

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/api/status", response_model=StatusResponse)
async def status(
    settings: Settings = Depends(get_settings),
    session_store: SessionStore = Depends(get_session_store),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> StatusResponse:
    key_set = bool(settings.openai_api_key)
    return StatusResponse(
        generation="openai" if key_set else "extractive",
        model=settings.openai_model if key_set else None,
        retrieval="hybrid",
        embedding_model=settings.embedding_model,
        embedding_state=embedding_service.state,
        vector_store="chroma",
        vector_store_state=session_store.vector_store.state,
        history_store="sqlite",
        history_store_state=session_store.history_store.state,
    )
