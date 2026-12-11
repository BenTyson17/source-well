from __future__ import annotations

import json
import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.stores.session_utils import session_key

logger = logging.getLogger(__name__)


class HistoryStore:
    """SQLite-backed store for per-session conversation turns."""

    def __init__(self, db_path: Path, max_turns: int = 20) -> None:
        self.db_path = db_path
        self.max_turns = max_turns
        self.state = "not_initialized"

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.db_path), timeout=10)
        try:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_history (
                    session_key TEXT PRIMARY KEY,
                    turns_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def load(self, session_id: str) -> list[dict[str, Any]]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT turns_json FROM chat_history WHERE session_key = ?",
                (session_key(session_id),),
            ).fetchone()
        self.state = "ready"
        if not row:
            return []
        try:
            turns = json.loads(row[0])
        except (TypeError, json.JSONDecodeError):
            logger.warning("Ignoring malformed saved chat history for one session.")
            return []
        return turns[-self.max_turns :] if isinstance(turns, list) else []

    def save(self, session_id: str, turns: list[dict[str, Any]]) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO chat_history (session_key, turns_json, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(session_key) DO UPDATE SET
                    turns_json = excluded.turns_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (session_key(session_id), json.dumps(turns, ensure_ascii=False)),
            )
            # Session cookies expire after 30 days; discard older abandoned histories.
            connection.execute(
                "DELETE FROM chat_history WHERE updated_at < datetime('now', '-30 days')"
            )
        self.state = "ready"

    def delete(self, session_id: str) -> None:
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM chat_history WHERE session_key = ?",
                (session_key(session_id),),
            )
        self.state = "ready"
