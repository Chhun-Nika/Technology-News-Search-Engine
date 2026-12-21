"""Article search HTTP endpoint."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from backend.app.api.schemas import (
    ArticleResponse,
    RetrievalMethod,
    SearchHitResponse,
    SearchResponse,
)
from backend.app.retrieval.bm25 import BM25Retriever
from backend.app.retrieval.dense import DenseRetriever
from backend.app.retrieval.hybrid import HybridRetriever
from backend.app.retrieval.tfidf import TfidfRetriever

router = APIRouter(tags=["search"])


@router.get("/search", response_model=SearchResponse)
async def search_articles(
    request: Request,
    query: str = Query(min_length=1, max_length=1000),
    top_k: int = Query(default=10, ge=1, le=100),
    method: RetrievalMethod = RetrievalMethod.BM25,
) -> SearchResponse:
    """Return article results using the selected retrieval method.

    BM25, TF-IDF, dense, and hybrid retrieval use the same result contract.
    """
    retriever: BM25Retriever | TfidfRetriever | DenseRetriever | HybridRetriever | None = getattr(
        request.app.state,
        {
            RetrievalMethod.BM25: "bm25_retriever",
            RetrievalMethod.TFIDF: "tfidf_retriever",
            RetrievalMethod.DENSE: "dense_retriever",
            RetrievalMethod.HYBRID: "hybrid_retriever",
        }[method],
        None,
    )
    if retriever is None:
        raise HTTPException(status_code=503, detail=f"{method.value} search is not ready.")

    try:
        if method in {
            RetrievalMethod.BM25,
            RetrievalMethod.TFIDF,
            RetrievalMethod.HYBRID,
        }:
            response = retriever.search(query.strip(), top_k=top_k)
            results = response.results
            normalized_query = response.query
        else:
            results = retriever.search(query.strip(), top_k=top_k)
            normalized_query = query.strip()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (OSError, RuntimeError) as exc:
        raise HTTPException(
            status_code=503,
            detail=f"{method.value} search is temporarily unavailable.",
        ) from exc

    hits = [
        SearchHitResponse(
            article=ArticleResponse.model_validate(result.article),
            score=float(result.score or 0.0),
            rank=getattr(result, "rank", rank),
        )
        for rank, result in enumerate(results, start=1)
    ]
    return SearchResponse(query=normalized_query, method=method, results=hits)
