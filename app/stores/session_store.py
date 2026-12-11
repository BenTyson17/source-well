from __future__ import annotations

import logging
from typing import Any

from app.stores.history_store import HistoryStore
from app.stores.vector_store import VectorStore

logger = logging.getLogger(__name__)


class SessionStore:
    """Coordinates per-session document caches and persistent chat history."""

    def __init__(
        self,
        vector_store: VectorStore,
        history_store: HistoryStore,
        max_history_turns: int = 20,
    ) -> None:
        self.vector_store = vector_store
        self.history_store = history_store
        self.max_history_turns = max_history_turns
        self.libraries: dict[str, list[dict[str, Any]]] = {}
        self.loaded_sessions: set[str] = set()
        self.conversations: dict[str, list[dict[str, Any]]] = {}
        self.loaded_histories: set[str] = set()

    def ensure_session(self, session_id: str) -> None:
        self.libraries.setdefault(session_id, [])
        self.conversations.setdefault(session_id, [])
        if session_id not in self.loaded_histories:
            try:
                self.conversations[session_id] = self.history_store.load(session_id)
                self.loaded_histories.add(session_id)
            except Exception as exc:
                self.history_store.state = "unavailable"
                self.loaded_histories.add(session_id)
                logger.warning("Could not load saved chat history: %s", type(exc).__name__)

    def ensure_library_loaded(self, session_id: str) -> list[dict[str, Any]]:
        library = self.libraries.setdefault(session_id, [])
        if session_id in self.loaded_sessions:
            return library
        restored = self.vector_store.restore_session_library(session_id)
        self.libraries[session_id] = restored
        self.loaded_sessions.add(session_id)
        return restored

    def add_document(self, session_id: str, document: dict[str, Any]) -> None:
        self.vector_store.persist_document(session_id, document)
        self.libraries.setdefault(session_id, []).append(document)

    def remove_document(self, session_id: str, document_id: str) -> bool:
        docs = self.libraries.get(session_id, [])
        document = next((doc for doc in docs if doc["id"] == document_id), None)
        if not document:
            return False
        vector_ids = [chunk["vector_id"] for chunk in document["chunks"] if chunk.get("vector_id")]
        self.vector_store.delete_document(vector_ids)
        self.libraries[session_id] = [doc for doc in docs if doc["id"] != document_id]
        return True

    def get_history(self, session_id: str) -> list[dict[str, Any]]:
        return self.conversations.setdefault(session_id, [])

    def append_turn(self, session_id: str, turn: dict[str, Any]) -> None:
        history = self.conversations.setdefault(session_id, [])
        history.append(turn)
        del history[: -self.max_history_turns]

    def persist_history(self, session_id: str) -> None:
        self.history_store.save(session_id, self.get_history(session_id))

    def clear_history(self, session_id: str) -> None:
        self.history_store.delete(session_id)
        self.conversations.setdefault(session_id, []).clear()
        self.loaded_histories.add(session_id)
