from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Centralized application settings loaded once from environment variables."""

    app_directory: Path
    frontend_dist_directory: Path
    max_upload_bytes: int = 8 * 1024 * 1024
    max_pdf_pages: int = 200
    chunk_size: int = 1100
    chunk_overlap: int = 160
    max_history_turns: int = 20
    openai_api_key: str | None = None
    openai_model: str = "gpt-6.2-astra"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_path: Path = Path("data/chroma")
    chat_history_path: Path = Path("data/chroma/chat_history.sqlite3")
    chroma_collection: str = "sourcewell_chunks"
    environment: str = "development"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @classmethod
    def from_env(cls) -> Settings:
        app_dir = Path(__file__).resolve().parent
        root_dir = app_dir.parent
        chroma_path = Path(os.getenv("CHROMA_PATH", str(root_dir / "data" / "chroma")))
        chat_history_path = Path(
            os.getenv("CHAT_HISTORY_PATH", str(chroma_path / "chat_history.sqlite3"))
        )
        return cls(
            app_directory=app_dir,
            frontend_dist_directory=root_dir / "frontend" / "dist",
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            openai_model=os.getenv("OPENAI_MODEL", "gpt-6.2-astra"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"),
            chroma_path=chroma_path,
            chat_history_path=chat_history_path,
            environment=os.getenv("ENVIRONMENT", "development"),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
