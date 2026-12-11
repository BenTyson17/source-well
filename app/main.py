from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.routers import chat_router, documents_router, health_router
from app.services.embeddings import EmbeddingService
from app.stores.history_store import HistoryStore
from app.stores.session_store import SessionStore
from app.stores.vector_store import VectorStore


def create_app(
    settings: Settings | None = None,
    embedding_service: EmbeddingService | None = None,
) -> FastAPI:
    """Create and wire the FastAPI application without module-level mutable globals."""
    resolved_settings = settings or get_settings()
    resolved_embeddings = embedding_service or EmbeddingService(
        model_name=resolved_settings.embedding_model
    )
    vector_store = VectorStore(
        chroma_path=resolved_settings.chroma_path,
        collection_name=resolved_settings.chroma_collection,
    )
    history_store = HistoryStore(
        db_path=resolved_settings.chat_history_path,
        max_turns=resolved_settings.max_history_turns,
    )
    session_store = SessionStore(
        vector_store=vector_store,
        history_store=history_store,
        max_history_turns=resolved_settings.max_history_turns,
    )

    application = FastAPI(title="Sourcewell", version="2.0.0")
    application.state.settings = resolved_settings
    application.state.embedding_service = resolved_embeddings
    application.state.session_store = session_store

    application.include_router(health_router)
    application.include_router(documents_router)
    application.include_router(chat_router)

    dist_assets = resolved_settings.frontend_dist_directory / "assets"
    if dist_assets.is_dir():
        application.mount("/assets", StaticFiles(directory=dist_assets), name="assets")

    @application.get("/", include_in_schema=False)
    async def home() -> FileResponse:
        dist_index = resolved_settings.frontend_dist_directory / "index.html"
        if dist_index.is_file():
            return FileResponse(dist_index)
        raise HTTPException(status_code=404, detail="Frontend bundle not found. Run `npm run build` in frontend/.")

    return application


app = create_app()
