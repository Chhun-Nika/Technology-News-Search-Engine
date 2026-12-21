"""Shared request and response schemas for the backend HTTP API."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RetrievalMethod(str, Enum):
    """Search implementations available through the article search endpoint."""

    BM25 = "bm25"
    TFIDF = "tfidf"
    DENSE = "dense"
    HYBRID = "hybrid"


class ArticleResponse(BaseModel):
    """Normalized article fields required by the current frontend."""

    model_config = ConfigDict(extra="allow")

    doc_id: str
    source_row_number: int | None = None
    title: str
    content: str
    published_at: str | None = None
    url: str | None = None
    source: str | None = None
    word_count: int | None = None
    quality_score: float | None = None
    content_hash: str | None = None
    bias_analysis: str | dict[str, object] | None = None


class SearchHitResponse(BaseModel):
    """A ranked article hit shared across retrieval methods."""

    article: ArticleResponse
    score: float
    rank: int


class SearchResponse(BaseModel):
    """Search result envelope returned by GET /search."""

    query: str
    method: RetrievalMethod
    results: list[SearchHitResponse]


class RagAskRequest(BaseModel):
    """Question submitted to the RAG endpoint."""

    question: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=10)


class RagSourceResponse(BaseModel):
    """One source returned with a generated RAG answer."""

    citation_id: str
    doc_id: str
    title: str
    source: str | None = None
    published_at: str | None = None
    url: str | None = None
    rank: int
    score: float | None = None
    excerpt: str


class RagResponse(BaseModel):
    """Generated answer and the article sources supplied to the model."""

    query: str
    answer: str
    sources: list[RagSourceResponse]
    model: str


class HealthResponse(BaseModel):
    """Basic API process health response."""

    status: str
