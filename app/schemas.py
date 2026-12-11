from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class StatusResponse(BaseModel):
    generation: Literal["openai", "extractive"]
    model: str | None
    retrieval: str
    embedding_model: str
    embedding_state: str
    vector_store: str
    vector_store_state: str
    history_store: str
    history_store_state: str


class DocumentSummary(BaseModel):
    id: str
    name: str
    chunks: int
    characters: int


class DocumentListResponse(BaseModel):
    documents: list[DocumentSummary]


class UploadDocumentResponse(BaseModel):
    document: DocumentSummary


class OkResponse(BaseModel):
    ok: bool


class QuestionRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class ChatSource(BaseModel):
    number: int
    name: str
    passage: int
    text: str


class ChatTurn(BaseModel):
    question: str
    answer: str
    sources: list[ChatSource]
    mode: str


class ChatHistoryResponse(BaseModel):
    turns: list[ChatTurn]
