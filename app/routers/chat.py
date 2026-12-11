from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings
from app.dependencies import (
    get_embedding_service,
    get_session_id,
    get_session_store,
    get_settings,
)
from app.schemas import ChatHistoryResponse, ChatTurn, OkResponse, QuestionRequest
from app.services.embeddings import EmbeddingService
from app.services.generation import (
    contextualize_follow_up,
    extractive_answer,
    generate_openai_answer,
    validate_generated_citations,
)
from app.services.retrieval import retrieve
from app.stores.session_store import SessionStore

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])


async def _save_chat_turn(
    session_store: SessionStore,
    session_id: str,
    question: str,
    answer: str,
    sources: list[dict[str, Any]],
    mode: str,
) -> ChatTurn:
    turn = {"question": question, "answer": answer, "sources": sources, "mode": mode}
    session_store.append_turn(session_id, turn)
    try:
        await asyncio.to_thread(session_store.persist_history, session_id)
    except Exception as exc:
        session_store.history_store.state = "unavailable"
        logger.warning("Could not persist chat history: %s", type(exc).__name__)
    return ChatTurn(**turn)


@router.get("/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    session_id: str = Depends(get_session_id),
    session_store: SessionStore = Depends(get_session_store),
) -> ChatHistoryResponse:
    turns = session_store.get_history(session_id)
    return ChatHistoryResponse(turns=[ChatTurn(**turn) for turn in turns])


@router.delete("/history", response_model=OkResponse)
async def clear_chat_history(
    session_id: str = Depends(get_session_id),
    session_store: SessionStore = Depends(get_session_store),
) -> OkResponse:
    try:
        await asyncio.to_thread(session_store.clear_history, session_id)
    except Exception as exc:
        session_store.history_store.state = "unavailable"
        raise HTTPException(
            status_code=503,
            detail="Could not clear saved chat history.",
        ) from exc
    return OkResponse(ok=True)


@router.post("", response_model=ChatTurn)
async def chat(
    body: QuestionRequest,
    session_id: str = Depends(get_session_id),
    settings: Settings = Depends(get_settings),
    session_store: SessionStore = Depends(get_session_store),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> ChatTurn:
    try:
        library = await asyncio.to_thread(session_store.ensure_library_loaded, session_id)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="The local ChromaDB store is unavailable.",
        ) from exc

    question = body.question.strip()
    if len(question) < 2:
        raise HTTPException(status_code=422, detail="Question must be at least 2 characters.")

    history = session_store.get_history(session_id)
    search_question = contextualize_follow_up(question, history)
    context_question = history[-1]["question"] if search_question != question else ""

    matches = await asyncio.to_thread(
        retrieve,
        search_question,
        library,
        embedding_service=embedding_service,
        vector_store=session_store.vector_store,
        session_id=session_id,
    )
    if not matches:
        answer = (
            "I could not find a relevant passage in your documents. "
            "Try different wording or upload a document about this topic."
        )
        return await _save_chat_turn(session_store, session_id, question, answer, [], "abstained")

    sources = [
        {
            "number": i + 1,
            "name": item["name"],
            "passage": item["number"],
            "text": item["text"],
        }
        for i, item in enumerate(matches)
    ]

    if not settings.openai_api_key:
        answer, answered = extractive_answer(question, sources, context_question)
        mode = "extractive" if answered else "abstained"
        return await _save_chat_turn(session_store, session_id, question, answer, sources, mode)

    try:
        answer = await asyncio.to_thread(
            generate_openai_answer,
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            question=question,
            sources=sources,
            history=history,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="The model request failed. Check the server API key and model setting.",
        ) from exc

    if not validate_generated_citations(answer, sources):
        logger.warning("Rejected a generated answer with missing or unknown citation markers.")
        answer = "I could not verify the answer citations. Please review the source passages below."
        return await _save_chat_turn(
            session_store,
            session_id,
            question,
            answer,
            sources,
            "citation_check_failed",
        )

    return await _save_chat_turn(session_store, session_id, question, answer, sources, "generated")
