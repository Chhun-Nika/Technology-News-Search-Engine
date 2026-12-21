"""Fuse BM25 and dense article rankings with reciprocal rank fusion."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from backend.app.indexing.dense_index import DEFAULT_INDEX_DIR, DEFAULT_MODEL_NAME
from backend.app.indexing.inverted_index import DEFAULT_CORPUS_PATH, DEFAULT_INDEX_PATH
from backend.app.retrieval.bm25 import BM25Retriever
from backend.app.retrieval.dense import DEFAULT_RRF_K, DenseRetriever
from backend.app.retrieval.results import RetrievalResponse, SearchResult

DEFAULT_HYBRID_CANDIDATES = 100


class HybridRetriever:
    """Combine BM25 and dense results using weighted RRF (default k=60)."""

    def __init__(
        self,
        index_path: str | Path = DEFAULT_INDEX_PATH,
        corpus_path: str | Path = DEFAULT_CORPUS_PATH,
        dense_index_dir: str | Path = DEFAULT_INDEX_DIR,
        *,
        model_name: str = DEFAULT_MODEL_NAME,
        rrf_k: int = DEFAULT_RRF_K,
        bm25_weight: float = 1.0,
        dense_weight: float = 1.0,
        bm25_candidates: int = DEFAULT_HYBRID_CANDIDATES,
        dense_candidates: int = DEFAULT_HYBRID_CANDIDATES,
        bm25_k1: float = 1.5,
        bm25_b: float = 0.75,
        bm25_title_weight: float = 2.0,
        bm25_content_weight: float = 1.0,
        dense_title_weight: float = 2.0,
        dense_content_weight: float = 1.0,
        pipeline: Any | None = None,
        bm25_retriever: BM25Retriever | None = None,
        dense_retriever: DenseRetriever | None = None,
    ) -> None:
        if not isinstance(rrf_k, int) or isinstance(rrf_k, bool) or rrf_k < 1:
            raise ValueError("rrf_k must be a positive integer.")
        if any(not math.isfinite(weight) or weight < 0 for weight in (bm25_weight, dense_weight)):
            raise ValueError("Hybrid retriever weights must be non-negative and finite.")
        if bm25_weight + dense_weight <= 0:
            raise ValueError("At least one hybrid retriever weight must be positive.")
        if any(
            not isinstance(candidate_count, int)
            or isinstance(candidate_count, bool)
            or candidate_count < 1
            for candidate_count in (bm25_candidates, dense_candidates)
        ):
            raise ValueError("Candidate limits must be positive integers.")

        self.rrf_k = rrf_k
        self.bm25_weight = float(bm25_weight)
        self.dense_weight = float(dense_weight)
        self.bm25_candidates = bm25_candidates
        self.dense_candidates = dense_candidates
        self._owns_bm25 = bm25_retriever is None
        self._owns_dense = dense_retriever is None
        self.bm25 = bm25_retriever or BM25Retriever(
            index_path,
            corpus_path,
            k1=bm25_k1,
            b=bm25_b,
            title_score_weight=bm25_title_weight,
            content_score_weight=bm25_content_weight,
            pipeline=pipeline,
        )
        try:
            self.dense = dense_retriever or DenseRetriever(
                dense_index_dir,
                corpus_path,
                model_name=model_name,
                title_weight=dense_title_weight,
                content_weight=dense_content_weight,
                rrf_k=DEFAULT_RRF_K,
                title_candidates=max(100, dense_candidates),
                content_candidates=max(500, dense_candidates),
            )
        except Exception:
            if self._owns_bm25:
                self.bm25.close()
            raise

    @property
    def parameters(self) -> dict[str, float | int]:
        """Return the RRF and candidate settings used for this searcher."""
        return {
            "rrf_k": self.rrf_k,
            "bm25_weight": self.bm25_weight,
            "dense_weight": self.dense_weight,
            "bm25_candidates": self.bm25_candidates,
            "dense_candidates": self.dense_candidates,
        }

    def close(self) -> None:
        """Release retrieval resources created by this hybrid retriever."""
        if self._owns_bm25:
            self.bm25.close()

    def __enter__(self) -> "HybridRetriever":
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def search(self, query: str, *, top_k: int = 10) -> RetrievalResponse:
        """Search BM25 and dense retrieval, then return their fused ranking."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")
        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
            raise ValueError("top_k must be a positive integer.")

        sparse_results = self.bm25.search(query, top_k=self.bm25_candidates).results
        dense_results = self.dense.search(query, top_k=self.dense_candidates)
        sparse_by_id = {result.doc_id: result for result in sparse_results}
        dense_by_id = {result.doc_id: result for result in dense_results}

        sparse_ranks = {result.doc_id: rank for rank, result in enumerate(sparse_results, start=1)}
        dense_ranks = {result.doc_id: rank for rank, result in enumerate(dense_results, start=1)}
        candidate_ids = set(sparse_by_id) | set(dense_by_id)
        fused_scores: dict[str, float] = {}
        for doc_id in candidate_ids:
            score = 0.0
            if doc_id in sparse_ranks:
                score += self.bm25_weight / (self.rrf_k + sparse_ranks[doc_id])
            if doc_id in dense_ranks:
                score += self.dense_weight / (self.rrf_k + dense_ranks[doc_id])
            fused_scores[doc_id] = score

        sorted_ids = sorted(candidate_ids, key=lambda doc_id: (-fused_scores[doc_id], doc_id))[:top_k]
        results: list[SearchResult] = []
        for doc_id in sorted_ids:
            sparse_result = sparse_by_id.get(doc_id)
            dense_result = dense_by_id.get(doc_id)
            article = sparse_result.article if sparse_result is not None else dense_result.article
            sparse_rank = sparse_ranks.get(doc_id)
            dense_rank = dense_ranks.get(doc_id)
            results.append(
                SearchResult(
                    doc_id=doc_id,
                    article=article,
                    score=fused_scores[doc_id],
                    score_components={
                        "bm25_rank": float(sparse_rank or 0),
                        "dense_rank": float(dense_rank or 0),
                        "bm25_score": float(sparse_result.score or 0.0) if sparse_result else 0.0,
                        "dense_score": float(dense_result.score) if dense_result else 0.0,
                        "bm25_rrf_contribution": (
                            self.bm25_weight / (self.rrf_k + sparse_rank) if sparse_rank else 0.0
                        ),
                        "dense_rrf_contribution": (
                            self.dense_weight / (self.rrf_k + dense_rank) if dense_rank else 0.0
                        ),
                    },
                    evidence=dense_result.passage_text if dense_result is not None else None,
                )
            )
        return RetrievalResponse(query=query, results=tuple(results))
