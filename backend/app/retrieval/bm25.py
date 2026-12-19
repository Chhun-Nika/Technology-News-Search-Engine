"""Field-aware BM25 retrieval over the persisted inverted indexes."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from backend.app.corpus import process_text
from backend.app.indexing.inverted_index import DEFAULT_CORPUS_PATH, DEFAULT_INDEX_PATH
from backend.app.retrieval.boolean_retrieval import BooleanRetriever
from backend.app.retrieval.results import RetrievalResponse, SearchResult


def bm25_idf(document_count: int, document_frequency: int) -> float:
    """Return positive Okapi BM25 IDF: ln(1 + (N - df + 0.5)/(df + 0.5))."""
    if document_count < 1:
        raise ValueError("document_count must be positive.")
    if not 0 <= document_frequency <= document_count:
        raise ValueError("document_frequency must be between zero and document_count.")
    return math.log(1.0 + (document_count - document_frequency + 0.5) / (document_frequency + 0.5))


def bm25_term_contribution(
    term_frequency: int,
    document_length: int,
    average_document_length: float,
    document_count: int,
    document_frequency: int,
    *,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    """Calculate one query term's BM25 contribution in one document field."""
    if k1 <= 0 or not math.isfinite(k1):
        raise ValueError("k1 must be a positive finite number.")
    if not 0 <= b <= 1 or not math.isfinite(b):
        raise ValueError("b must be between zero and one.")
    if term_frequency < 0 or document_length < 0:
        raise ValueError("Term frequency and document length cannot be negative.")
    if term_frequency == 0 or average_document_length <= 0:
        return 0.0

    idf = bm25_idf(document_count, document_frequency)
    length_normalization = 1.0 - b + b * document_length / average_document_length
    tf_component = term_frequency * (k1 + 1.0) / (term_frequency + k1 * length_normalization)
    return idf * tf_component


class BM25Retriever:
    """Rank article records with field-specific BM25 and configurable parameters."""

    def __init__(
        self,
        index_path: str | Path = DEFAULT_INDEX_PATH,
        corpus_path: str | Path = DEFAULT_CORPUS_PATH,
        *,
        k1: float = 1.5,
        b: float = 0.75,
        title_score_weight: float = 2.0,
        content_score_weight: float = 1.0,
        pipeline: Any | None = None,
    ) -> None:
        if k1 <= 0 or not math.isfinite(k1):
            raise ValueError("k1 must be a positive finite number.")
        if not 0 <= b <= 1 or not math.isfinite(b):
            raise ValueError("b must be between zero and one.")
        if title_score_weight < 0 or content_score_weight < 0:
            raise ValueError("Field score weights cannot be negative.")
        if title_score_weight + content_score_weight <= 0:
            raise ValueError("At least one field score weight must be positive.")

        self.k1 = float(k1)
        self.b = float(b)
        self.title_score_weight = float(title_score_weight)
        self.content_score_weight = float(content_score_weight)
        self._article_store = BooleanRetriever(index_path, corpus_path, pipeline=pipeline)
        self.index = self._article_store.index
        self.pipeline = self._article_store.pipeline

    @property
    def parameters(self) -> dict[str, float]:
        return {
            "k1": self.k1,
            "b": self.b,
            "title_score_weight": self.title_score_weight,
            "content_score_weight": self.content_score_weight,
        }

    def close(self) -> None:
        self._article_store.close()

    def __enter__(self) -> "BM25Retriever":
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def _field_score(
        self,
        query_terms: tuple[str, ...],
        term_frequencies: dict[str, int],
        term_statistics: dict[str, dict[str, int]],
        document_length: int,
        average_document_length: float,
        field: str,
        document_count: int,
    ) -> float:
        df_field = f"{field}_document_frequency"
        return sum(
            bm25_term_contribution(
                term_frequencies.get(term, 0),
                document_length,
                average_document_length,
                document_count,
                term_statistics[term][df_field],
                k1=self.k1,
                b=self.b,
            )
            for term in query_terms
            if term in term_statistics and term_statistics[term][df_field] > 0
        )

    def search(self, query: str, *, top_k: int | None = 10) -> RetrievalResponse:
        """Return top BM25-ranked articles in the shared result format."""
        if top_k is not None and (not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1):
            raise ValueError("top_k must be a positive integer or None.")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        query_terms = tuple(dict.fromkeys(process_text(query, self.pipeline).tokens))
        if not query_terms:
            return RetrievalResponse(query=query, results=())

        term_statistics: dict[str, dict[str, int]] = {}
        candidate_ids: set[str] = set()
        for term in query_terms:
            statistics = self.index.term_statistics(term)
            if statistics is None:
                continue
            term_statistics[term] = statistics
            if statistics["title_document_frequency"]:
                candidate_ids.update(posting["doc_id"] for posting in self.index.title_postings(term))
            if statistics["content_document_frequency"]:
                candidate_ids.update(posting["doc_id"] for posting in self.index.content_postings(term))

        if not candidate_ids:
            return RetrievalResponse(query=query, results=())

        collection = self.index.collection_statistics
        document_count = int(collection["document_count"])
        average_lengths = {
            "title": float(collection["average_title_length"]),
            "content": float(collection["average_content_length"]),
        }
        field_weights_sum = self.title_score_weight + self.content_score_weight
        ranked: list[SearchResult] = []
        for doc_id in candidate_ids:
            metadata = self.index.document(doc_id)
            if metadata is None:
                continue
            title_tf = self.index.document_term_frequencies(doc_id, "title")
            content_tf = self.index.document_term_frequencies(doc_id, "content")
            title_score = self._field_score(
                query_terms, title_tf, term_statistics, metadata["title_length"],
                average_lengths["title"], "title", document_count,
            )
            content_score = self._field_score(
                query_terms, content_tf, term_statistics, metadata["content_length"],
                average_lengths["content"], "content", document_count,
            )
            title_contribution = self.title_score_weight * title_score / field_weights_sum
            content_contribution = self.content_score_weight * content_score / field_weights_sum
            final_score = title_contribution + content_contribution
            if final_score <= 0:
                continue
            article = self._article_store.article_record(doc_id)
            if article is None:
                continue
            ranked.append(SearchResult(
                doc_id=doc_id,
                article=article,
                score=final_score,
                score_components={
                    "title_bm25": title_score,
                    "content_bm25": content_score,
                    "weighted_title_contribution": title_contribution,
                    "weighted_content_contribution": content_contribution,
                },
            ))

        ranked.sort(key=lambda result: (-float(result.score), result.doc_id))
        if top_k is not None:
            ranked = ranked[:top_k]
        return RetrievalResponse(query=query, results=tuple(ranked))
