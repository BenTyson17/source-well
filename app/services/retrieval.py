from __future__ import annotations

import logging
import math
import re
from collections import Counter
from typing import Any

from app.services.embeddings import EmbeddingService
from app.services.text import tokenize
from app.stores.vector_store import VectorStore

logger = logging.getLogger(__name__)

_QUESTION_LINE_PATTERN = re.compile(
    r"(?m)^\s*(?:[-*•]\s*)?(?:who|what|when|where|why|which|how)\b[^\r\n]*$",
    re.IGNORECASE,
)


def retrieve(
    question: str,
    library: list[dict[str, Any]],
    *,
    embedding_service: EmbeddingService | None = None,
    vector_store: VectorStore | None = None,
    use_semantic: bool = True,
    session_id: str | None = None,
) -> list[dict[str, Any]]:
    """Rank chunks using BM25 lexical scoring fused with local semantic similarity."""
    query_terms = list(dict.fromkeys(tokenize(question)))
    chunks = [chunk for document in library for chunk in document["chunks"]]
    if not chunks:
        return []

    scoring_text = [_QUESTION_LINE_PATTERN.sub("", chunk["text"]) for chunk in chunks]
    token_lists = [tokenize(text) for text in scoring_text]
    average_length = sum(map(len, token_lists)) / max(len(token_lists), 1)
    document_frequency = {
        term: sum(term in terms for terms in token_lists) for term in query_terms
    }
    bm25_scores: dict[int, float] = {}
    for index, (terms, text_for_score) in enumerate(zip(token_lists, scoring_text)):
        counts = Counter(terms)
        score = 0.0
        for term in query_terms:
            frequency = counts[term]
            if frequency:
                df = document_frequency[term]
                inverse_frequency = math.log(1 + (len(chunks) - df + 0.5) / (df + 0.5))
                length_factor = 1.2 * (0.25 + 0.75 * len(terms) / max(average_length, 1))
                score += inverse_frequency * (frequency * 2.2) / (frequency + length_factor)
        if len(question) > 3 and question.casefold().strip() in text_for_score.casefold():
            score *= 1.4
        if score > 0:
            bm25_scores[index] = score

    semantic_scores: dict[int, float] = {}
    embedded = [index for index, chunk in enumerate(chunks) if chunk.get("embedding")]
    if use_semantic and embedded and embedding_service is not None:
        try:
            query_vector = embedding_service.embed_texts([f"query: {question}"])[0]
            vector_indices = {
                chunk.get("vector_id"): index
                for index, chunk in enumerate(chunks)
                if chunk.get("vector_id")
            }
            if session_id and vector_indices and vector_store is not None:
                result = vector_store.query(
                    session_id=session_id,
                    query_vector=query_vector,
                    n_results=min(len(vector_indices), 100),
                )
                for vector_id, distance in zip(result["ids"][0], result["distances"][0]):
                    if vector_id in vector_indices:
                        semantic_scores[vector_indices[vector_id]] = 1.0 - float(distance)
            else:
                query_norm = math.sqrt(sum(value * value for value in query_vector)) or 1.0
                for index in embedded:
                    vector = chunks[index]["embedding"]
                    vector_norm = math.sqrt(sum(value * value for value in vector)) or 1.0
                    semantic_scores[index] = sum(
                        a * b for a, b in zip(query_vector, vector)
                    ) / (query_norm * vector_norm)
        except Exception as exc:
            if session_id and vector_store is not None:
                vector_store.state = "unavailable"
            embedding_service.state = "unavailable"
            logger.warning(
                "Semantic query failed; using local vectors or lexical retrieval: %s",
                type(exc).__name__,
            )

    # Reject completely off-topic queries that have zero lexical overlap and weak semantic match.
    if not bm25_scores and (
        not semantic_scores or max(semantic_scores.values()) < 0.65
    ):
        return []

    bm25_order = sorted(bm25_scores, key=bm25_scores.get, reverse=True)
    semantic_order = sorted(semantic_scores, key=semantic_scores.get, reverse=True)
    fused: dict[int, float] = {}
    reciprocal_rank_constant = 60
    for order in (bm25_order, semantic_order):
        for rank, index in enumerate(order, start=1):
            fused[index] = fused.get(index, 0.0) + 1 / (reciprocal_rank_constant + rank)
    if not semantic_order:
        fused = dict(bm25_scores)

    ranked_indices = sorted(fused, key=fused.get, reverse=True)
    unique: list[dict[str, Any]] = []
    seen_text: set[str] = set()
    for index in ranked_indices:
        chunk = chunks[index]
        normalized = re.sub(r"\s+", " ", chunk["text"]).strip().casefold()
        if normalized in seen_text:
            continue
        seen_text.add(normalized)
        unique.append(
            {
                **chunk,
                "score": fused[index],
                "bm25_score": bm25_scores.get(index, 0.0),
                "semantic_score": semantic_scores.get(index),
            }
        )
        if len(unique) == 4:
            break
    return unique
