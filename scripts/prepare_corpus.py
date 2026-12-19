"""Prepare normalized article JSONL and a validation report from raw Parquet."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.corpus import (  # noqa: E402
    CorpusLoadError,
    handle_duplicates,
    load_articles,
    load_english_pipeline,
    process_texts,
)
from backend.app.corpus.text_processing import SPACY_MODEL  # noqa: E402

DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "techcrunch_articles.parquet"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "techcrunch_articles.jsonl"


def _write_json_atomic(path: Path, value: Any) -> None:
    """Write UTF-8 JSON through a temporary file in the destination directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as output_file:
            temporary_path = Path(output_file.name)
            json.dump(value, output_file, ensure_ascii=False, indent=2)
            output_file.write("\n")
        temporary_path.replace(path)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def _write_jsonl_atomic(path: Path, records: tuple[Any, ...], *, batch_size: int) -> None:
    """Write normalized records plus retrieval tokens, replacing output on success."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    pipeline = load_english_pipeline()

    def article_texts():
        for record in records:
            yield record.title
            yield record.content

    processed_texts = iter(process_texts(article_texts(), pipeline, batch_size=batch_size))
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as output_file:
            temporary_path = Path(output_file.name)
            for record in records:
                prepared_record = record.to_dict()
                prepared_record["title_tokens"] = list(next(processed_texts).tokens)
                prepared_record["content_tokens"] = list(next(processed_texts).tokens)
                output_file.write(json.dumps(prepared_record, ensure_ascii=False, separators=(",", ":")))
                output_file.write("\n")
        temporary_path.replace(path)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def prepare_corpus(input_path: Path, output_path: Path, report_path: Path, *, batch_size: int = 128) -> dict[str, Any]:
    """Load, normalize, conservatively deduplicate, and persist corpus records."""
    input_path = input_path.expanduser().resolve()
    output_path = output_path.expanduser().resolve()
    report_path = report_path.expanduser().resolve()
    if input_path in {output_path, report_path}:
        raise ValueError("Input and output/report paths must be different files.")
    if output_path == report_path:
        raise ValueError("The corpus output and report must use different paths.")

    load_report = load_articles(input_path, batch_size=batch_size)
    duplicate_report = handle_duplicates(load_report.records)
    summary: dict[str, Any] = {
        "input_path": str(input_path),
        "output_path": str(output_path),
        "records_read": load_report.records_read,
        "normalized_records": len(load_report.records),
        "records_written": len(duplicate_report.records),
        "text_processing": f"spaCy {SPACY_MODEL} lemmatization with project stop-word and technical-term rules",
        "fully_identical_records_removed": len(duplicate_report.removed_source_rows),
        "removed_source_rows": list(duplicate_report.removed_source_rows),
        "duplicate_review_flags": [asdict(flag) for flag in duplicate_report.flags],
        "validation_issues": [asdict(issue) for issue in load_report.issues],
    }

    _write_jsonl_atomic(output_path, duplicate_report.records, batch_size=batch_size)
    summary["report_path"] = str(report_path)
    _write_json_atomic(report_path, summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prepare normalized JSONL article records from the local raw Parquet corpus."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help=f"Raw Parquet input (default: {DEFAULT_INPUT})")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help=f"Processed JSONL output (default: {DEFAULT_OUTPUT})")
    parser.add_argument(
        "--report", type=Path, default=None,
        help="Diagnostics JSON output (default: <output-name>.report.json)",
    )
    parser.add_argument("--batch-size", type=int, default=128, help="Rows per processing batch (default: 128)")
    args = parser.parse_args()
    report_path = args.report or args.output.with_name(f"{args.output.stem}.report.json")

    try:
        if args.batch_size < 1:
            raise ValueError("--batch-size must be a positive integer.")
        summary = prepare_corpus(args.input, args.output, report_path, batch_size=args.batch_size)
    except (CorpusLoadError, OSError, RuntimeError, ValueError) as error:
        print(f"Corpus preparation failed: {error}", file=sys.stderr)
        return 1

    print(f"Rows read: {summary['records_read']:,}")
    print(f"Normalized records: {summary['normalized_records']:,}")
    print(f"Records written: {summary['records_written']:,}")
    print(f"Exact normalized duplicates removed: {summary['fully_identical_records_removed']:,}")
    print(f"Duplicate review flags: {len(summary['duplicate_review_flags']):,}")
    print(f"Validation errors: {sum(item['severity'] == 'error' for item in summary['validation_issues']):,}")
    print(f"Processed corpus: {args.output.resolve()}")
    print(f"Diagnostics report: {report_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
