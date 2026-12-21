"""Ask a question against the local corpus using hybrid retrieval and Gemini."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.rag.generator import GenerationError  # noqa: E402
from backend.app.rag.pipeline import create_default_pipeline  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Answer a question from the prepared news corpus using Gemini and hybrid retrieval."
    )
    parser.add_argument("question", help="Question to answer from retrieved news articles.")
    args = parser.parse_args()

    pipeline = None
    try:
        pipeline = create_default_pipeline()
        response = pipeline.answer(args.question)
    except (FileNotFoundError, GenerationError, RuntimeError, ValueError, OSError) as error:
        print(f"RAG request failed: {error}", file=sys.stderr)
        return 1
    finally:
        if pipeline is not None:
            pipeline.retriever.close()
            close_generator = getattr(pipeline.generator, "close", None)
            if close_generator is not None:
                close_generator()

    print(response.answer)
    if response.sources:
        print("\nSources:")
        for source in response.sources:
            published = f" ({source.published_at})" if source.published_at else ""
            print(f"[{source.citation_id}] {source.title}{published}")
            if source.url:
                print(f"    {source.url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
