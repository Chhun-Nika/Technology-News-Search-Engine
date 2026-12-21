"""Retrieval-augmented answering over the project's hybrid article retriever."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Protocol

from backend.app.rag.generator import TextGenerator
from backend.app.retrieval.results import RetrievalResponse, SearchResult


class Retriever(Protocol):
    """Interface required by the RAG pipeline."""

    def search(self, query: str, *, top_k: int = 10) -> RetrievalResponse: ...


@dataclass(frozen=True)
class RagSettings:
    """Runtime options for retrieval depth and evidence sent to the LLM."""

    top_k: int = 5
    max_evidence_chars: int = 4000

    def __post_init__(self) -> None:
        if self.top_k < 1:
            raise ValueError("top_k must be positive.")
        if self.max_evidence_chars < 100:
            raise ValueError("max_evidence_chars must be at least 100.")

    @classmethod
    def from_env(cls) -> "RagSettings":
        """Read optional retrieval settings from environment variables."""
        return cls(
            top_k=int(os.getenv("RAG_TOP_K", "5")),
            max_evidence_chars=int(os.getenv("RAG_MAX_EVIDENCE_CHARS", "4000")),
        )


@dataclass(frozen=True)
class RagSource:
    """A retrieved article and the bounded passage supplied to the model."""

    citation_id: str
    doc_id: str
    title: str
    source: str | None
    published_at: str | None
    url: str | None
    rank: int
    score: float | None
    excerpt: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "citation_id": self.citation_id,
            "doc_id": self.doc_id,
            "title": self.title,
            "source": self.source,
            "published_at": self.published_at,
            "url": self.url,
            "rank": self.rank,
            "score": self.score,
            "excerpt": self.excerpt,
        }


@dataclass(frozen=True)
class RagResponse:
    """Generated answer and source references from one RAG request."""

    query: str
    answer: str
    sources: tuple[RagSource, ...]
    model: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "answer": self.answer,
            "sources": [source.to_dict() for source in self.sources],
            "model": self.model,
        }


class RagPipeline:
    """Retrieve evidence, ask the hosted model, and return trusted source metadata."""

    def __init__(
        self,
        retriever: Retriever,
        generator: TextGenerator,
        *,
        settings: RagSettings | None = None,
        model_name: str = "gemini-3.8-flash",
    ) -> None:
        self.retriever = retriever
        self.generator = generator
        self.settings = settings or RagSettings()
        self.model_name = model_name

    def answer(self, question: str, *, top_k: int | None = None) -> RagResponse:
        """Retrieve hybrid results and generate an answer grounded in their evidence."""
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty.")
        if top_k is not None and (not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1):
            raise ValueError("top_k must be a positive integer or None.")
        normalized_question = question.strip()
        retrieval = self.retriever.search(
            normalized_question,
            top_k=top_k if top_k is not None else self.settings.top_k,
        )
        sources = tuple(
            self._source_from_result(result, rank)
            for rank, result in enumerate(retrieval.results, start=1)
        )
        if not sources:
            return RagResponse(
                query=normalized_question,
                answer="I could not find relevant articles in the news corpus to answer this question.",
                sources=(),
                model=self.model_name,
            )

        context = self._format_context(sources)
        generated = self.generator.generate(question=normalized_question, context=context)
        return RagResponse(
            query=normalized_question,
            answer=generated,
            sources=sources,
            model=self.model_name,
        )

    def _source_from_result(self, result: SearchResult, rank: int) -> RagSource:
        article = result.article
        content = result.evidence or article.get("content") or ""
        excerpt = str(content).strip()[: self.settings.max_evidence_chars]
        return RagSource(
            citation_id=f"S{rank}",
            doc_id=result.doc_id,
            title=str(article.get("title") or "Untitled article"),
            source=article.get("source"),
            published_at=article.get("published_at"),
            url=article.get("url"),
            rank=rank,
            score=result.score,
            excerpt=excerpt,
        )

    @staticmethod
    def _format_context(sources: tuple[RagSource, ...]) -> str:
        blocks = []
        for source in sources:
            metadata = [source.title]
            if source.source:
                metadata.append(f"Publisher: {source.source}")
            if source.published_at:
                metadata.append(f"Published: {source.published_at}")
            if source.url:
                metadata.append(f"URL: {source.url}")
            blocks.append(
                f"[{source.citation_id}] {' | '.join(metadata)}\n{source.excerpt}"
            )
        return "\n\n---\n\n".join(blocks)


def create_default_pipeline() -> RagPipeline:
    """Build the project's default hybrid-retrieval + Gemini RAG pipeline."""
    from backend.app.rag.generator import GeminiGenerator
    from backend.app.retrieval.hybrid import HybridRetriever

    generator = GeminiGenerator.from_env()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    return RagPipeline(
        HybridRetriever(),
        generator,
        settings=RagSettings.from_env(),
        model_name=model_name,
    )
