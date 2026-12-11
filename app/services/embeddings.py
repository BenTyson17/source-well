from __future__ import annotations

from typing import Any


class EmbeddingService:
    """Lazy-loading wrapper around FastEmbed for local CPU embeddings."""

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5") -> None:
        self.model_name = model_name
        self.state = "not_loaded"
        self._model: Any | None = None

    def get_model(self) -> Any:
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(model_name=self.model_name)
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors = [vector.tolist() for vector in self.get_model().embed(texts)]
        self.state = "ready"
        return vectors
