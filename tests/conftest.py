from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.embeddings import EmbeddingService


class DeterministicTestEmbeddings(EmbeddingService):
    """Fast offline embedder for API integration tests."""

    def __init__(self) -> None:
        super().__init__(model_name="test-deterministic-embedder")

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            buckets = [0.0] * 32
            for token in text.casefold().split():
                digest = hashlib.sha256(token.encode("utf-8")).digest()
                idx = digest[0] % 32
                sign = 1.0 if digest[1] % 2 == 0 else -1.0
                buckets[idx] += sign
            norm = sum(v * v for v in buckets) ** 0.5 or 1.0
            vectors.append([v / norm for v in buckets])
        self.state = "ready"
        return vectors


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    app_dir = Path(__file__).resolve().parents[1] / "app"
    root_dir = app_dir.parent
    chroma_dir = tmp_path / "chroma"
    return Settings(
        app_directory=app_dir,
        frontend_dist_directory=root_dir / "frontend" / "dist",
        chroma_path=chroma_dir,
        chat_history_path=chroma_dir / "chat_history.sqlite3",
        environment="test",
    )


@pytest.fixture()
def client(test_settings: Settings) -> TestClient:
    app = create_app(
        settings=test_settings,
        embedding_service=DeterministicTestEmbeddings(),
    )
    return TestClient(app)
