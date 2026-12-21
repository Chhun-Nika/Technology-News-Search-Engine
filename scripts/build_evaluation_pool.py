"""Run retrieval methods for evaluation queries and build a blinded judging pool."""

from __future__ import annotations

import argparse
import gc
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.corpus import load_english_pipeline  # noqa: E402
from backend.app.indexing.inverted_index import DEFAULT_CORPUS_PATH, DEFAULT_INDEX_PATH  # noqa: E402
from backend.app.retrieval.bm25 import BM25Retriever  # noqa: E402
from backend.app.retrieval.dense import DenseRetriever  # noqa: E402
from backend.app.retrieval.hybrid import HybridRetriever  # noqa: E402
from backend.app.retrieval.tfidf import TfidfRetriever  # noqa: E402

EVALUATION_DIR = PROJECT_ROOT / "data" / "evaluation"
DEFAULT_QUERIES_PATH = EVALUATION_DIR / "queries.json"
DEFAULT_RUNS_PATH = EVALUATION_DIR / "retrieval-runs.json"
DEFAULT_POOL_PATH = EVALUATION_DIR / "candidate-pool.json"


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as input_file:
        payload = json.load(input_file)
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object in {path}.")
    return payload


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8", newline="\n") as output_file:
        json.dump(payload, output_file, ensure_ascii=False, indent=2)
        output_file.write("\n")
    temp_path.replace(path)


def build_runs_and_pool(
    *,
    queries_path: Path,
    runs_path: Path,
    pool_path: Path,
    corpus_path: Path,
    index_path: Path,
    dense_index_path: Path,
    top_k: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run TF-IDF, BM25, dense, and hybrid search and construct their per-query pool."""
    if top_k < 1:
        raise ValueError("top_k must be a positive integer.")

    query_records = _read_json(queries_path).get("queries")
    if not isinstance(query_records, list) or not query_records:
        raise ValueError(f"No queries found in {queries_path}.")

    queries: list[dict[str, str]] = []
    seen_query_ids: set[str] = set()
    for record in query_records:
        if not isinstance(record, dict):
            raise ValueError("Each query must be a JSON object.")
        query_id, query_text = record.get("query_id"), record.get("text")
        if not isinstance(query_id, str) or not query_id.strip():
            raise ValueError("Every query must have a non-empty query_id.")
        if not isinstance(query_text, str) or not query_text.strip():
            raise ValueError(f"Query {query_id!r} has no non-empty text.")
        if query_id in seen_query_ids:
            raise ValueError(f"Duplicate query_id {query_id!r}.")
        seen_query_ids.add(query_id)
        queries.append({"query_id": query_id, "text": query_text.strip()})

    pipeline = load_english_pipeline()
    runs: dict[str, dict[str, list[str]]] = {"tfidf": {}, "bm25": {}, "dense": {}, "hybrid": {}}
    scores: dict[str, dict[str, dict[str, float]]] = {"tfidf": {}, "bm25": {}, "dense": {}, "hybrid": {}}
    pool_by_query: dict[str, dict[str, dict[str, Any]]] = {}

    with TfidfRetriever(index_path, corpus_path, pipeline=pipeline) as tfidf, BM25Retriever(
        index_path, corpus_path, pipeline=pipeline
    ) as bm25:
        dense = DenseRetriever(index_dir=dense_index_path, corpus_path=corpus_path)
        systems = {"tfidf": tfidf, "bm25": bm25, "dense": dense}
        for query in queries:
            query_id, query_text = query["query_id"], query["text"]
            pool_by_query[query_id] = {}
            for system_name, retriever in systems.items():
                response = retriever.search(query_text, top_k=top_k)
                results = response.results if system_name != "dense" else response
                doc_ids: list[str] = []
                scores[system_name][query_id] = {}
                for rank, result in enumerate(results, start=1):
                    doc_ids.append(result.doc_id)
                    score = getattr(result, "score", None)
                    if score is not None:
                        scores[system_name][query_id][result.doc_id] = float(score)
                    candidate = pool_by_query[query_id].setdefault(
                        result.doc_id,
                        {"doc_id": result.doc_id, "ranks": {}, "scores": {}},
                    )
                    candidate["ranks"][system_name] = rank
                    if score is not None:
                        candidate["scores"][system_name] = float(score)
                runs[system_name][query_id] = doc_ids

        # Release the standalone encoder before HybridRetriever loads its own BGE instance.
        del systems, retriever, dense, response, results
        gc.collect()

        with HybridRetriever(
            index_path=index_path,
            corpus_path=corpus_path,
            dense_index_dir=dense_index_path,
            pipeline=pipeline,
            bm25_candidates=max(100, top_k),
            dense_candidates=max(100, top_k),
            dense_title_weight=2.0,
            dense_content_weight=1.0,
            bm25_weight=1.0,
            dense_weight=1.0,
        ) as hybrid:
            for query in queries:
                query_id, query_text = query["query_id"], query["text"]
                response = hybrid.search(query_text, top_k=top_k)
                doc_ids = []
                scores["hybrid"][query_id] = {}
                for rank, result in enumerate(response.results, start=1):
                    doc_ids.append(result.doc_id)
                    score = float(result.score) if result.score is not None else None
                    if score is not None:
                        scores["hybrid"][query_id][result.doc_id] = score
                    candidate = pool_by_query[query_id].setdefault(
                        result.doc_id,
                        {"doc_id": result.doc_id, "ranks": {}, "scores": {}},
                    )
                    candidate["ranks"]["hybrid"] = rank
                    if score is not None:
                        candidate["scores"]["hybrid"] = score
                runs["hybrid"][query_id] = doc_ids
                print(
                    f"{query_id}: "
                    + ", ".join(f"{name}={len(runs[name][query_id])}" for name in runs)
                    + f"; pool={len(pool_by_query[query_id])}"
                )

    runs_payload = {
        "schema_version": 1,
        "top_k": top_k,
        "queries_file": str(queries_path.relative_to(PROJECT_ROOT)) if queries_path.is_relative_to(PROJECT_ROOT) else str(queries_path),
        "runs": runs,
        "scores": scores,
    }
    pool_payload = {
        "schema_version": 1,
        "pooling_depth": top_k,
        "runs": [{"run_id": name, "depth": top_k} for name in runs],
        "queries": [
            {
                "query_id": query["query_id"],
                "candidates": list(pool_by_query[query["query_id"]].values()),
            }
            for query in queries
        ],
    }
    _atomic_write_json(runs_path, runs_payload)
    _atomic_write_json(pool_path, pool_payload)
    return runs_payload, pool_payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run TF-IDF, BM25, dense, and hybrid retrieval for evaluation queries; save runs and candidate pool."
    )
    parser.add_argument("--top-k", type=int, default=10, help="Results per system and query (default: 10).")
    parser.add_argument("--queries", type=Path, default=DEFAULT_QUERIES_PATH, help="Evaluation queries JSON.")
    parser.add_argument("--runs-out", type=Path, default=DEFAULT_RUNS_PATH, help="Ranked runs output JSON.")
    parser.add_argument("--pool-out", type=Path, default=DEFAULT_POOL_PATH, help="Candidate pool output JSON.")
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS_PATH, help="Processed article JSONL.")
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX_PATH, help="Persisted inverted index SQLite file.")
    parser.add_argument(
        "--dense-index", type=Path,
        default=PROJECT_ROOT / "data" / "indexes" / "chroma",
        help="Persistent Chroma index directory.",
    )
    args = parser.parse_args()

    try:
        build_runs_and_pool(
            queries_path=args.queries.expanduser().resolve(),
            runs_path=args.runs_out.expanduser().resolve(),
            pool_path=args.pool_out.expanduser().resolve(),
            corpus_path=args.corpus.expanduser().resolve(),
            index_path=args.index.expanduser().resolve(),
            dense_index_path=args.dense_index.expanduser().resolve(),
            top_k=args.top_k,
        )
    except (FileNotFoundError, OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        print(f"Evaluation pool generation failed: {error}", file=sys.stderr)
        return 1

    print(f"Saved ranked runs: {args.runs_out}")
    print(f"Saved candidate pool: {args.pool_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
