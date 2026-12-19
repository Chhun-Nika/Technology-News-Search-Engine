"""Build the project's persistent field-aware inverted index."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.indexing.inverted_index import (  # noqa: E402
    DEFAULT_CORPUS_PATH,
    DEFAULT_INDEX_PATH,
    IndexBuildError,
    build_inverted_index,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a persistent inverted index from the processed JSONL corpus.")
    parser.add_argument("--input", type=Path, default=DEFAULT_CORPUS_PATH, help=f"Processed corpus (default: {DEFAULT_CORPUS_PATH})")
    parser.add_argument("--output", type=Path, default=DEFAULT_INDEX_PATH, help=f"SQLite index (default: {DEFAULT_INDEX_PATH})")
    args = parser.parse_args()
    try:
        summary = build_inverted_index(args.input, args.output)
    except (IndexBuildError, OSError, ValueError) as error:
        print(f"Index build failed: {error}", file=sys.stderr)
        return 1

    print(f"Documents indexed: {summary.documents_indexed:,}")
    print(f"Combined vocabulary size: {summary.vocabulary_size:,}")
    print(f"Title vocabulary size: {summary.title_vocabulary_size:,}")
    print(f"Content vocabulary size: {summary.content_vocabulary_size:,}")
    print(f"Title token occurrences: {summary.total_title_tokens:,}")
    print(f"Content token occurrences: {summary.total_content_tokens:,}")
    print(f"Saved index: {summary.index_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
