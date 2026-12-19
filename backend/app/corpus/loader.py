"""Load the local raw Parquet corpus and validate normalized article records."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pyarrow.parquet as pq

DEFAULT_RAW_PATH = Path(__file__).resolve().parents[3] / "data" / "raw" / "techcrunch_articles.parquet"
REQUIRED_SOURCE_FIELDS = {"title", "content"}
OPTIONAL_SOURCE_FIELDS = {
    "publish_date", "url", "word_count", "quality_score", "content_hash", "bias_analysis"
}
NORMALIZED_SCHEMA = {
    "doc_id": "string (required)",
    "source_row_number": "integer (required; one-based row in source Parquet)",
    "title": "string (required)",
    "content": "string (required)",
    "published_at": "ISO 8601 UTC string or null",
    "url": "string or null",
    "source": "string (required; TechCrunch)",
    "word_count": "integer or null",
    "quality_score": "float or null",
    "content_hash": "string or null",
    "bias_analysis": "string or null",
}


@dataclass(frozen=True)
class ArticleRecord:
    """Normalized application record. Title and content remain unchanged."""

    doc_id: str
    source_row_number: int
    title: str
    content: str
    published_at: str | None
    url: str | None
    source: str
    word_count: int | None
    quality_score: float | None
    content_hash: str | None
    bias_analysis: str | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ValidationIssue:
    """A validation diagnostic; row numbers are one-based (0 means dataset-level)."""

    row_number: int
    field: str
    code: str
    message: str
    severity: str = "error"


@dataclass(frozen=True)
class CorpusLoadReport:
    """Loaded normalized records and diagnostics; records are not deduplicated."""

    source_path: Path
    records_read: int
    records: tuple[ArticleRecord, ...]
    issues: tuple[ValidationIssue, ...]

    @property
    def error_count(self) -> int:
        return sum(issue.severity == "error" for issue in self.issues)

    @property
    def warning_count(self) -> int:
        return sum(issue.severity == "warning" for issue in self.issues)

    @property
    def invalid_row_numbers(self) -> tuple[int, ...]:
        return tuple(sorted({issue.row_number for issue in self.issues if issue.severity == "error" and issue.row_number > 0}))


class CorpusLoadError(ValueError):
    """Raised when the source file or top-level schema cannot be loaded."""


def _is_empty(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _parse_datetime(value: Any) -> str | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, time.min)
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _identity_key(row: dict[str, Any], published_at: str | None) -> str | None:
    url = row.get("url")
    if isinstance(url, str) and url.strip():
        return f"url:{url.strip()}"
    source_hash = row.get("content_hash")
    if isinstance(source_hash, str) and source_hash.strip():
        return f"content_hash:{source_hash.strip().lower()}"
    title, content = row.get("title"), row.get("content")
    if _is_empty(title) and published_at is None and _is_empty(content):
        return None
    identity = {
        "source": "TechCrunch",
        "title": " ".join(title.split()) if isinstance(title, str) else None,
        "published_at": published_at,
        "content": content if isinstance(content, str) else None,
    }
    canonical = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return f"record:{canonical}"


def _make_doc_id(identity_key: str) -> str:
    digest = hashlib.sha256(identity_key.encode("utf-8")).hexdigest()
    return f"tc_{digest}"


def _optional_string(value: Any, row_number: int, field: str, issues: list[ValidationIssue]) -> str | None:
    if _is_empty(value):
        return None
    if not isinstance(value, str):
        issues.append(ValidationIssue(row_number, field, "invalid_type", "Expected a string; normalized as null.", "warning"))
        return None
    return value


def _normalize_row(row: dict[str, Any], row_number: int, issues: list[ValidationIssue]) -> ArticleRecord | None:
    title, content = row.get("title"), row.get("content")
    invalid_required = False
    for field, value in (("title", title), ("content", content)):
        if _is_empty(value):
            issues.append(ValidationIssue(row_number, field, "missing_required", "Required value is missing or blank."))
            invalid_required = True
        elif not isinstance(value, str):
            issues.append(ValidationIssue(row_number, field, "invalid_type", "Required value must be a string."))
            invalid_required = True

    published_at = None
    if not _is_empty(row.get("publish_date")):
        published_at = _parse_datetime(row.get("publish_date"))
        if published_at is None:
            issues.append(ValidationIssue(row_number, "publish_date", "invalid_datetime", "Could not parse date; normalized as null.", "warning"))

    identity_key = _identity_key(row, published_at)
    if identity_key is None:
        issues.append(ValidationIssue(row_number, "doc_id", "missing_identity", "No URL, content hash, or fallback identity fields are available."))
        invalid_required = True
    if invalid_required:
        return None

    url = _optional_string(row.get("url"), row_number, "url", issues)
    if url is not None:
        parsed = urlparse(url)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            issues.append(ValidationIssue(row_number, "url", "invalid_url", "Expected an absolute HTTP(S) URL; normalized as null.", "warning"))
            url = None

    word_count = row.get("word_count")
    if _is_empty(word_count):
        word_count = None
    elif not isinstance(word_count, int) or isinstance(word_count, bool) or word_count < 0:
        issues.append(ValidationIssue(row_number, "word_count", "invalid_integer", "Expected a non-negative integer; normalized as null.", "warning"))
        word_count = None

    quality_score = row.get("quality_score")
    if _is_empty(quality_score):
        quality_score = None
    elif isinstance(quality_score, (int, float)) and not isinstance(quality_score, bool) and math.isfinite(float(quality_score)):
        quality_score = float(quality_score)
    else:
        issues.append(ValidationIssue(row_number, "quality_score", "invalid_number", "Expected a finite number; normalized as null.", "warning"))
        quality_score = None

    return ArticleRecord(
        doc_id=_make_doc_id(identity_key),
        source_row_number=row_number,
        title=title,
        content=content,
        published_at=published_at,
        url=url,
        source="TechCrunch",
        word_count=word_count,
        quality_score=quality_score,
        content_hash=_optional_string(row.get("content_hash"), row_number, "content_hash", issues),
        bias_analysis=_optional_string(row.get("bias_analysis"), row_number, "bias_analysis", issues),
    )


def load_articles(path: str | Path | None = None, *, batch_size: int = 512) -> CorpusLoadReport:
    """Read local Parquet data and return normalized records plus explicit diagnostics.

    Missing/invalid required values generate errors and are omitted from
    ``records``. Invalid optional values become ``None`` with warnings. Duplicate
    handling is performed separately; source row numbers remain attached for
    traceability.
    """
    source_path = (Path(path) if path is not None else DEFAULT_RAW_PATH).expanduser().resolve()
    if not source_path.is_file():
        raise CorpusLoadError(f"Raw Parquet dataset does not exist: {source_path}")
    if batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    try:
        parquet_file = pq.ParquetFile(source_path)
    except Exception as exc:
        raise CorpusLoadError(f"Could not read Parquet dataset at {source_path}: {exc}") from exc

    available = set(parquet_file.schema_arrow.names)
    missing_required = REQUIRED_SOURCE_FIELDS - available
    if missing_required:
        raise CorpusLoadError(f"Dataset is missing required source fields: {sorted(missing_required)}")

    issues: list[ValidationIssue] = []
    for field in sorted(OPTIONAL_SOURCE_FIELDS - available):
        issues.append(ValidationIssue(0, field, "missing_optional_column", "Optional source field is absent; normalized values will be null.", "warning"))

    records: list[ArticleRecord] = []
    first_row_for_id: dict[str, int] = {}
    records_read = 0
    for batch in parquet_file.iter_batches(batch_size=batch_size):
        for row in batch.to_pylist():
            records_read += 1
            article = _normalize_row(row, records_read, issues)
            if article is None:
                continue
            first_row = first_row_for_id.get(article.doc_id)
            if first_row is not None:
                issues.append(ValidationIssue(records_read, "doc_id", "duplicate_id", f"ID collides with source row {first_row}; record retained for duplicate review.", "warning"))
            else:
                first_row_for_id[article.doc_id] = records_read
            records.append(article)

    return CorpusLoadReport(source_path, records_read, tuple(records), tuple(issues))
