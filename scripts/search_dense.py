"""Run a local dense search against the prepared TechCrunch article index."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.retrieval.dense import DenseRetriever  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Search the local dense article index.")
    parser.add_argument("query", help="Search query text.")
    parser.add_argument("--top-k", type=int, default=10, help="Number of article results.")
    parser.add_argument("--title-weight", type=float, default=1.0, help="Weighted RRF contribution for title rank.")
    parser.add_argument("--content-weight", type=float, default=1.0, help="Weighted RRF contribution for content rank.")
    args = parser.parse_args()

    try:
        retriever = DenseRetriever(
            title_weight=args.title_weight,
            content_weight=args.content_weight,
        )
        results = retriever.search(args.query, top_k=args.top_k)
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as error:
        print(f"Dense search failed: {error}", file=sys.stderr)
        return 1

    if not results:
        print("No results found.")
        return 0

    for result in results:
        article = result.article
        print(f"{result.rank}. {article['title']} (RRF {result.score:.6f})")
        print(
            f"   title rank: {result.title_rank}; content rank: {result.content_rank}; "
            f"doc_id: {result.doc_id}"
        )
        print(f"   {article.get('published_at') or 'Date unknown'} | {article.get('url') or 'No URL'}")
        print(f"   {result.to_dict()['snippet'][:240]}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
