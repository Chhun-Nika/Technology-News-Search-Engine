"""Standard ranking metrics for offline retrieval evaluation."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


Qrels = Mapping[str, Mapping[str, int]]
Run = Mapping[str, Sequence[str]]


def precision_at_k(ranked_doc_ids: Sequence[str], relevance: Mapping[str, int], k: int) -> float:
    """Fraction of the first k retrieved documents judged relevant (grade > 0)."""
    _validate_k(k)
    top = list(ranked_doc_ids[:k])
    if not top:
        return 0.0
    return sum(relevance.get(doc_id, 0) > 0 for doc_id in top) / len(top)


def recall_at_k(ranked_doc_ids: Sequence[str], relevance: Mapping[str, int], k: int) -> float:
    """Recall at k against relevant documents present in the supplied (possibly pooled) qrels."""
    _validate_k(k)
    relevant_ids = {doc_id for doc_id, grade in relevance.items() if grade > 0}
    if not relevant_ids:
        return 0.0
    return len(set(ranked_doc_ids[:k]) & relevant_ids) / len(relevant_ids)


def reciprocal_rank_at_k(ranked_doc_ids: Sequence[str], relevance: Mapping[str, int], k: int) -> float:
    """Reciprocal rank of the first relevant result in the first k positions."""
    _validate_k(k)
    for rank, doc_id in enumerate(ranked_doc_ids[:k], start=1):
        if relevance.get(doc_id, 0) > 0:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked_doc_ids: Sequence[str], relevance: Mapping[str, int], k: int) -> float:
    """Normalized discounted cumulative gain using graded relevance labels."""
    _validate_k(k)
    gains = [relevance.get(doc_id, 0) for doc_id in ranked_doc_ids[:k]]
    dcg = sum((2**grade - 1) / math.log2(rank + 1) for rank, grade in enumerate(gains, start=1))
    ideal = sorted(relevance.values(), reverse=True)[:k]
    idcg = sum((2**grade - 1) / math.log2(rank + 1) for rank, grade in enumerate(ideal, start=1))
    return dcg / idcg if idcg else 0.0


def evaluate_run(run: Run, qrels: Qrels, *, k: int = 10) -> dict[str, float]:
    """Average P@k, pooled R@k, MRR@k, and nDCG@k across queries with judgments."""
    _validate_k(k)
    query_ids = [query_id for query_id in run if query_id in qrels]
    if not query_ids:
        raise ValueError("No query IDs are shared by the run and qrels.")
    return {
        f"P@{k}": sum(precision_at_k(run[qid], qrels[qid], k) for qid in query_ids) / len(query_ids),
        f"pooled R@{k}": sum(recall_at_k(run[qid], qrels[qid], k) for qid in query_ids) / len(query_ids),
        f"MRR@{k}": sum(reciprocal_rank_at_k(run[qid], qrels[qid], k) for qid in query_ids) / len(query_ids),
        f"nDCG@{k}": sum(ndcg_at_k(run[qid], qrels[qid], k) for qid in query_ids) / len(query_ids),
    }


def _validate_k(k: int) -> None:
    if not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer.")
