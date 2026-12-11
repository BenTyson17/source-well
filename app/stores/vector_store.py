from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.services.text import tokenize
from app.stores.session_utils import session_key

logger = logging.getLogger(__name__)


class VectorStore:
    """ChromaDB persistent vector store scoped by hashed session key."""

    def __init__(self, chroma_path: Path, collection_name: str = "sourcewell_chunks") -> None:
        self.chroma_path = chroma_path
        self.collection_name = collection_name
        self.state = "not_initialized"
        self._collection: Any | None = None

    def get_collection(self) -> Any:
        """Open or reuse the local persistent Chroma collection."""
        if self._collection is not None:
            return self._collection
        import chromadb

        self.chroma_path.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(self.chroma_path))
        self._collection = client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )
        self.state = "ready"
        return self._collection

    def persist_document(self, session_id: str, document: dict[str, Any]) -> None:
        chunks = document["chunks"]
        if not chunks or any(not chunk.get("embedding") for chunk in chunks):
            self.state = "unavailable"
            raise RuntimeError("The document has no complete embedding set to store in ChromaDB.")
        collection = self.get_collection()
        skey = session_key(session_id)
        collection.upsert(
            ids=[chunk["vector_id"] for chunk in chunks],
            embeddings=[chunk["embedding"] for chunk in chunks],
            documents=[chunk["text"] for chunk in chunks],
            metadatas=[
                {
                    "session_key": skey,
                    "document_id": document["id"],
                    "filename": document["name"],
                    "chunk_number": chunk["number"],
                    "characters": document["characters"],
                }
                for chunk in chunks
            ],
        )
        self.state = "ready"

    def restore_session_library(self, session_id: str) -> list[dict[str, Any]]:
        try:
            result = self.get_collection().get(
                where={"session_key": session_key(session_id)},
                include=["documents", "metadatas", "embeddings"],
            )
            grouped: dict[str, dict[str, Any]] = {}
            for vector_id, chunk_text_value, metadata, embedding in zip(
                result["ids"],
                result["documents"],
                result["metadatas"],
                result["embeddings"],
            ):
                document_id = metadata["document_id"]
                document = grouped.setdefault(
                    document_id,
                    {
                        "id": document_id,
                        "name": metadata["filename"],
                        "text": "",
                        "characters": metadata["characters"],
                        "chunks": [],
                    },
                )
                document["chunks"].append(
                    {
                        "number": metadata["chunk_number"],
                        "text": chunk_text_value,
                        "terms": tokenize(chunk_text_value),
                        "name": metadata["filename"],
                        "embedding": (
                            embedding.tolist()
                            if hasattr(embedding, "tolist")
                            else list(embedding)
                        ),
                        "vector_id": vector_id,
                    }
                )
            restored = sorted(grouped.values(), key=lambda item: item["name"].casefold())
            for document in restored:
                document["chunks"].sort(key=lambda item: item["number"])
            self.state = "ready"
            return restored
        except Exception as exc:
            self.state = "unavailable"
            logger.exception("Could not restore a session from ChromaDB: %s", type(exc).__name__)
            raise

    def delete_document(self, vector_ids: list[str]) -> None:
        if not vector_ids:
            return
        self.get_collection().delete(ids=vector_ids)
        self.state = "ready"

    def query(
        self,
        session_id: str,
        query_vector: list[float],
        n_results: int,
    ) -> dict[str, Any]:
        result = self.get_collection().query(
            query_embeddings=[query_vector],
            n_results=n_results,
            where={"session_key": session_key(session_id)},
            include=["distances"],
        )
        self.state = "ready"
        return result
