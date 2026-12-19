"""Conservative duplicate detection for normalized article records."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit

from .loader import ArticleRecord


@dataclass(frozen=True)
class DuplicateFlag:
    """A review signal linking a later record to the first matching source row."""

    source_row_number: int
    duplicate_of_source_row: int
    signal: str
    title_content_comparison: str | None = None


@dataclass(frozen=True)
class DuplicateReport:
    """Deduplicated records plus removal and review-flag details."""

    records: tuple[ArticleRecord, ...]
    removed_source_rows: tuple[int, ...]
    flags: tuple[DuplicateFlag, ...]


def _canonical_url(value: str) -> str:
    parts = urlsplit(value.strip())
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), parts.path.rstrip("/"), parts.query, ""))


def _normalized_record_fingerprint(record: ArticleRecord) -> str:
    values = record.to_dict()
    values.pop("source_row_number", None)
    payload = json.dumps(values, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _signals(record: ArticleRecord) -> tuple[tuple[str, str], ...]:
    signals: list[tuple[str, str]] = []
    if record.url:
        signals.append(("url", _canonical_url(record.url)))
    if record.content_hash:
        signals.append(("content_hash", record.content_hash.strip().casefold()))
    if record.content:
        signals.append(("exact_content", record.content))
    title = re.sub(r"\s+", " ", record.title).strip().casefold()
    if title:
        signals.append(("normalized_title", title))
    return tuple(signals)


def handle_duplicates(records: Iterable[ArticleRecord]) -> DuplicateReport:
    """Remove only fully identical normalized records and flag other matches.

    A matching URL, source content hash, exact content, or normalized title is
    a review signal. Such records remain in the corpus because one matching
    field alone does not prove the records are interchangeable.
    """
    kept: list[ArticleRecord] = []
    removed: list[int] = []
    fingerprints: set[str] = set()
    for record in records:
        fingerprint = _normalized_record_fingerprint(record)
        if fingerprint in fingerprints:
            removed.append(record.source_row_number)
            continue
        fingerprints.add(fingerprint)
        kept.append(record)

    first_for_signal: dict[tuple[str, str], ArticleRecord] = {}
    flags: list[DuplicateFlag] = []
    for record in kept:
        for signal, value in _signals(record):
            key = (signal, value)
            first_record = first_for_signal.get(key)
            if first_record is None:
                first_for_signal[key] = record
            else:
                comparison = None
                if signal == "normalized_title":
                    comparison = "same content" if record.content == first_record.content else "different content"
                flags.append(DuplicateFlag(
                    record.source_row_number,
                    first_record.source_row_number,
                    signal,
                    comparison,
                ))

    return DuplicateReport(tuple(kept), tuple(removed), tuple(flags))
