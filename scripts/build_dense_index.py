"""Build separate persistent Chroma collections for dense article retrieval."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.indexing.dense_index import (  # noqa: E402
    DEFAULT_CHUNK_TOKENS,
    DEFAULT_CORPUS_PATH,
    DEFAULT_INDEX_DIR,
    DEFAULT_MODEL_NAME,
    DEFAULT_OVERLAP_TOKENS,
    build_dense_index,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build persistent Chroma title and content indexes from prepared article JSONL."
    )
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS_PATH, help="Prepared corpus JSONL path.")
    parser.add_argument("--index-dir", type=Path, default=DEFAULT_INDEX_DIR, help="Chroma persistence directory.")
    parser.add_argument("--model", default=DEFAULT_MODEL_NAME, help="Sentence Transformers model name.")
    parser.add_argument("--batch-size", type=int, default=32, help="Embedding batch size.")
    parser.add_argument("--chunk-tokens", type=int, default=DEFAULT_CHUNK_TOKENS, help="Target content tokens per passage.")
    parser.add_argument("--overlap-tokens", type=int, default=DEFAULT_OVERLAP_TOKENS, help="Target overlap tokens.")
    args = parser.parse_args()

    try:
        report = build_dense_index(
            args.corpus,
            args.index_dir,
            model_name=args.model,
            batch_size=args.batch_size,
            chunk_tokens=args.chunk_tokens,
            overlap_tokens=args.overlap_tokens,
        )
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as error:
        print(f"Dense index build failed: {error}", file=sys.stderr)
        return 1

    print(f"Articles indexed: {report.articles:,}")
    print(f"Title vectors: {report.title_vectors:,} ({report.title_collection})")
    print(f"Content passage vectors: {report.content_passage_vectors:,} ({report.content_collection})")
    print(f"Chroma index: {report.index_dir}")
    print(f"Index manifest: {report.manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
