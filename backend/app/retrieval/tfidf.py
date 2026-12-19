"""TF-IDF vector weighting for the separate title and content indexes."""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

from backend.app.corpus import process_text
from backend.app.indexing.inverted_index import DEFAULT_CORPUS_PATH, DEFAULT_INDEX_PATH, InvertedIndex
from backend.app.retrieval.boolean_retrieval import BooleanRetriever
from backend.app.retrieval.results import RetrievalResponse, SearchResult

# Initial field-score ratio for the later cosine-ranking step. Keep field
# vectors separate; combine their cosine scores with these weights.
TITLE_SCORE_WEIGHT = 2.0
CONTENT_SCORE_WEIGHT = 1.0


def term_frequency_weight(term_frequency: int) -> float:
    """Use raw term frequency: tf(t,d) equals the term's occurrence count."""
    if not isinstance(term_frequency, int) or isinstance(term_frequency, bool) or term_frequency < 0:
        raise ValueError("term_frequency must be a non-negative integer.")
    return float(term_frequency)


def inverse_document_frequency(document_count: int, document_frequency: int) -> float:
    """Return classic IDF: ln(N / df) for a term present in the corpus."""
    if document_count < 1:
        raise ValueError("document_count must be positive.")
    if not 1 <= document_frequency <= document_count:
        raise ValueError("document_frequency must be between one and document_count.")
    return math.log(document_count / document_frequency)


def tfidf_weights(term_frequencies: Mapping[str, int], index: InvertedIndex) -> dict[str, float]:
    """Calculate unnormalized TF-IDF weights for a query or one document field.

    IDF uses document frequency across the union of title and content, so each
    term has a shared IDF while title and content TF vectors remain distinct.
    Terms absent from the corpus vocabulary are ignored.
    """
    document_count = int(index.collection_statistics["document_count"])
    weights: dict[str, float] = {}
    for term, frequency in term_frequencies.items():
        tf_weight = term_frequency_weight(frequency)
        if tf_weight == 0:
            continue
        statistics = index.term_statistics(term)
        if statistics is None:
            continue
        idf_weight = inverse_document_frequency(document_count, statistics["document_frequency"])
        weights[term] = tf_weight * idf_weight
    return weights


def query_tfidf_weights(query: str, index: InvertedIndex, pipeline: Any) -> dict[str, float]:
    """Normalize a query with the shared spaCy pipeline and calculate its weights."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")
    query_terms = process_text(query, pipeline).tokens
    return tfidf_weights(Counter(query_terms), index)


def document_tfidf_weights(index: InvertedIndex, doc_id: str, field: str) -> dict[str, float]:
    """Calculate unnormalized TF-IDF weights for one title or content vector."""
    if index.document(doc_id) is None:
        raise KeyError(f"Document {doc_id!r} is not in this index.")
    document_count = int(index.collection_statistics["document_count"])
    statistics = index.document_term_statistics(doc_id, field)
    return {
        term: term_frequency_weight(values["term_frequency"])
        * inverse_document_frequency(document_count, values["document_frequency"])
        for term, values in statistics.items()
    }


def cosine_similarity(left: Mapping[str, float], right: Mapping[str, float]) -> float:
    """Return cosine similarity for sparse term-weight mappings."""
    left_norm = math.sqrt(math.fsum(weight * weight for weight in left.values()))
    right_norm = math.sqrt(math.fsum(weight * weight for weight in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    dot_product = math.fsum(weight * right.get(term, 0.0) for term, weight in left.items())
    return dot_product / (left_norm * right_norm)


class TfidfRetriever:
    """Rank article records by field-aware TF-IDF cosine similarity."""

    def __init__(
        self,
        index_path: str | Path = DEFAULT_INDEX_PATH,
        corpus_path: str | Path = DEFAULT_CORPUS_PATH,
        *,
        pipeline: Any | None = None,
    ) -> None:
        self._article_store = BooleanRetriever(index_path, corpus_path, pipeline=pipeline)
        self.index = self._article_store.index
        self.pipeline = self._article_store.pipeline

    def close(self) -> None:
        self._article_store.close()

    def __enter__(self) -> "TfidfRetriever":
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def search(self, query: str, *, top_k: int | None = 10) -> RetrievalResponse:
        """Return top cosine-ranked results with a 2:1 title/content score blend."""
        if top_k is not None and (not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1):
            raise ValueError("top_k must be a positive integer or None.")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        query_weights = query_tfidf_weights(query, self.index, self.pipeline)
        if not query_weights or not any(query_weights.values()):
            return RetrievalResponse(query=query, results=())

        candidate_ids: set[str] = set()
        for term, weight in query_weights.items():
            if weight > 0:
                candidate_ids.update(posting["doc_id"] for posting in self.index.title_postings(term))
                candidate_ids.update(posting["doc_id"] for posting in self.index.content_postings(term))

        denominator = TITLE_SCORE_WEIGHT + CONTENT_SCORE_WEIGHT
        ranked: list[SearchResult] = []
        for doc_id in candidate_ids:
            title_weights = document_tfidf_weights(self.index, doc_id, "title")
            content_weights = document_tfidf_weights(self.index, doc_id, "content")
            title_score = cosine_similarity(query_weights, title_weights)
            content_score = cosine_similarity(query_weights, content_weights)
            title_contribution = TITLE_SCORE_WEIGHT * title_score / denominator
            content_contribution = CONTENT_SCORE_WEIGHT * content_score / denominator
            score = title_contribution + content_contribution
            if score <= 0:
                continue
            article = self._article_store.article_record(doc_id)
            if article is None:
                continue
            ranked.append(SearchResult(
                doc_id=doc_id,
                article=article,
                score=score,
                score_components={
                    "title_cosine": title_score,
                    "content_cosine": content_score,
                    "weighted_title_contribution": title_contribution,
                    "weighted_content_contribution": content_contribution,
                },
            ))

        ranked.sort(key=lambda result: (-float(result.score), result.doc_id))
        if top_k is not None:
            ranked = ranked[:top_k]
        return RetrievalResponse(query=query, results=tuple(ranked))
