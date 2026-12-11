from __future__ import annotations

import secrets

from fastapi import Depends, Request, Response

from app.config import Settings
from app.services.embeddings import EmbeddingService
from app.stores.session_store import SessionStore


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_session_store(request: Request) -> SessionStore:
    return request.app.state.session_store


def get_embedding_service(request: Request) -> EmbeddingService:
    return request.app.state.embedding_service


def get_session_id(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
    session_store: SessionStore = Depends(get_session_store),
) -> str:
    session_id = request.cookies.get("sourcewell_session")
    if not session_id or len(session_id) > 100:
        session_id = secrets.token_urlsafe(32)
        response.set_cookie(
            "sourcewell_session",
            session_id,
            httponly=True,
            secure=settings.is_production,
            samesite="strict",
            max_age=30 * 86400,
        )
    session_store.ensure_session(session_id)
    return session_id
