"""Build and query a persistent, field-aware inverted index using SQLite."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

DEFAULT_CORPUS_PATH = Path(__file__).resolve().parents[3] / "data" / "processed" / "techcrunch_articles.jsonl"
DEFAULT_INDEX_PATH = Path(__file__).resolve().parents[3] / "data" / "indexes" / "inverted_index.sqlite3"
INDEX_SCHEMA_VERSION = 2


class IndexBuildError(ValueError):
    """Raised when the processed corpus cannot be indexed safely."""


@dataclass(frozen=True)
class IndexBuildSummary:
    documents_indexed: int
    vocabulary_size: int
    title_vocabulary_size: int
    content_vocabulary_size: int
    total_title_tokens: int
    total_content_tokens: int
    index_path: Path


def _create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        PRAGMA foreign_keys = ON;
        PRAGMA journal_mode = DELETE;
        CREATE TABLE documents (
            doc_id TEXT PRIMARY KEY,
            source_row_number INTEGER NOT NULL,
            title TEXT NOT NULL,
            published_at TEXT,
            url TEXT,
            source TEXT NOT NULL,
            title_length INTEGER NOT NULL,
            content_length INTEGER NOT NULL
        );
        CREATE TABLE title_postings (
            term TEXT NOT NULL,
            doc_id TEXT NOT NULL,
            term_frequency INTEGER NOT NULL,
            PRIMARY KEY (term, doc_id),
            FOREIGN KEY (doc_id) REFERENCES documents(doc_id)
        );
        CREATE INDEX title_postings_by_document ON title_postings(doc_id);
        CREATE TABLE content_postings (
            term TEXT NOT NULL,
            doc_id TEXT NOT NULL,
            term_frequency INTEGER NOT NULL,
            PRIMARY KEY (term, doc_id),
            FOREIGN KEY (doc_id) REFERENCES documents(doc_id)
        );
        CREATE INDEX content_postings_by_document ON content_postings(doc_id);
        CREATE TABLE term_statistics (
            term TEXT PRIMARY KEY,
            document_frequency INTEGER NOT NULL,
            title_document_frequency INTEGER NOT NULL,
            content_document_frequency INTEGER NOT NULL,
            collection_frequency_title INTEGER NOT NULL,
            collection_frequency_content INTEGER NOT NULL
        );
        CREATE TABLE collection_statistics (
            key TEXT PRIMARY KEY,
            value_json TEXT NOT NULL
        );
        CREATE TABLE index_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )


def _read_tokens(record: dict[str, Any], field: str, line_number: int) -> list[str]:
    tokens = record.get(field)
    if not isinstance(tokens, list) or any(not isinstance(token, str) or not token for token in tokens):
        raise IndexBuildError(f"Line {line_number}: {field} must be an array of non-empty strings.")
    return [token.casefold() for token in tokens]


def _index_into_database(corpus_path: Path, database_path: Path) -> tuple[int, int, int, int, int]:
    connection = sqlite3.connect(database_path)
    document_count = 0
    total_title_tokens = 0
    total_content_tokens = 0
    try:
        _create_schema(connection)
        with corpus_path.open("r", encoding="utf-8") as corpus_file, connection:
            for line_number, line in enumerate(corpus_file, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise IndexBuildError(f"Line {line_number}: invalid JSON: {exc.msg}.") from exc
                if not isinstance(record, dict):
                    raise IndexBuildError(f"Line {line_number}: expected a JSON object.")

                doc_id = record.get("doc_id")
                title = record.get("title")
                source = record.get("source")
                if not isinstance(doc_id, str) or not doc_id.strip():
                    raise IndexBuildError(f"Line {line_number}: doc_id must be a non-empty string.")
                if not isinstance(title, str) or not title.strip():
                    raise IndexBuildError(f"Line {line_number}: title must be a non-empty string.")
                if not isinstance(source, str) or not source.strip():
                    raise IndexBuildError(f"Line {line_number}: source must be a non-empty string.")
                title_tokens = _read_tokens(record, "title_tokens", line_number)
                content_tokens = _read_tokens(record, "content_tokens", line_number)
                title_counts = Counter(title_tokens)
                content_counts = Counter(content_tokens)
                source_row_number = record.get("source_row_number")
                if not isinstance(source_row_number, int) or isinstance(source_row_number, bool) or source_row_number < 1:
                    raise IndexBuildError(f"Line {line_number}: source_row_number must be a positive integer.")

                try:
                    connection.execute(
                        "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            doc_id, source_row_number, title, record.get("published_at"),
                            record.get("url"), source, len(title_tokens), len(content_tokens),
                        ),
                    )
                except sqlite3.IntegrityError as exc:
                    raise IndexBuildError(
                        f"Line {line_number}: duplicate doc_id {doc_id!r}; resolve the ID collision before indexing."
                    ) from exc

                connection.executemany(
                    "INSERT INTO title_postings (term, doc_id, term_frequency) VALUES (?, ?, ?)",
                    ((term, doc_id, frequency) for term, frequency in sorted(title_counts.items())),
                )
                connection.executemany(
                    "INSERT INTO content_postings (term, doc_id, term_frequency) VALUES (?, ?, ?)",
                    ((term, doc_id, frequency) for term, frequency in sorted(content_counts.items())),
                )
                document_count += 1
                total_title_tokens += len(title_tokens)
                total_content_tokens += len(content_tokens)

        if document_count == 0:
            raise IndexBuildError("The processed corpus contains no indexable records.")

        connection.execute(
            """WITH field_postings AS (
                   SELECT term, doc_id, term_frequency AS tf_title, 0 AS tf_content FROM title_postings
                   UNION ALL
                   SELECT term, doc_id, 0 AS tf_title, term_frequency AS tf_content FROM content_postings
               )
               INSERT INTO term_statistics
               (term, document_frequency, title_document_frequency, content_document_frequency,
                collection_frequency_title, collection_frequency_content)
               SELECT term,
                      COUNT(DISTINCT doc_id),
                      COUNT(DISTINCT CASE WHEN tf_title > 0 THEN doc_id END),
                      COUNT(DISTINCT CASE WHEN tf_content > 0 THEN doc_id END),
                      SUM(tf_title), SUM(tf_content)
               FROM field_postings GROUP BY term"""
        )
        vocabulary_size = connection.execute("SELECT COUNT(*) FROM term_statistics").fetchone()[0]
        title_vocabulary_size = connection.execute("SELECT COUNT(DISTINCT term) FROM title_postings").fetchone()[0]
        content_vocabulary_size = connection.execute("SELECT COUNT(DISTINCT term) FROM content_postings").fetchone()[0]
        collection_stats = {
            "document_count": document_count,
            "vocabulary_size": vocabulary_size,
            "title_vocabulary_size": title_vocabulary_size,
            "content_vocabulary_size": content_vocabulary_size,
            "total_title_tokens": total_title_tokens,
            "total_content_tokens": total_content_tokens,
            "average_title_length": total_title_tokens / document_count,
            "average_content_length": total_content_tokens / document_count,
        }
        connection.executemany(
            "INSERT INTO collection_statistics (key, value_json) VALUES (?, ?)",
            ((key, json.dumps(value)) for key, value in collection_stats.items()),
        )
        connection.executemany(
            "INSERT INTO index_metadata (key, value) VALUES (?, ?)",
            (("schema_version", str(INDEX_SCHEMA_VERSION)), ("token_fields", "title_tokens,content_tokens")),
        )
        connection.commit()
        return document_count, vocabulary_size, title_vocabulary_size, content_vocabulary_size, total_title_tokens + total_content_tokens
    finally:
        connection.close()


def build_inverted_index(
    corpus_path: str | Path = DEFAULT_CORPUS_PATH,
    index_path: str | Path = DEFAULT_INDEX_PATH,
) -> IndexBuildSummary:
    """Build a SQLite inverted index and atomically replace the prior index."""
    corpus = Path(corpus_path).expanduser().resolve()
    destination = Path(index_path).expanduser().resolve()
    if not corpus.is_file():
        raise IndexBuildError(f"Processed JSONL corpus does not exist: {corpus}")
    if corpus == destination:
        raise IndexBuildError("The index output path must differ from the corpus input path.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{destination.stem}.", suffix=".tmp.sqlite3", dir=destination.parent
    )
    os.close(file_descriptor)
    temporary_path = Path(temp_name)
    try:
        document_count, vocabulary_size, title_vocabulary_size, content_vocabulary_size, total_tokens = _index_into_database(corpus, temporary_path)
        with InvertedIndex(temporary_path) as index:
            stats = index.collection_statistics
        temporary_path.replace(destination)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise
    return IndexBuildSummary(
        documents_indexed=document_count,
        vocabulary_size=vocabulary_size,
        title_vocabulary_size=title_vocabulary_size,
        content_vocabulary_size=content_vocabulary_size,
        total_title_tokens=stats["total_title_tokens"],
        total_content_tokens=stats["total_content_tokens"],
        index_path=destination,
    )


class InvertedIndex:
    """Read-only query-time access to a persisted inverted index."""

    def __init__(self, path: str | Path = DEFAULT_INDEX_PATH) -> None:
        self.path = Path(path).expanduser().resolve()
        if not self.path.is_file():
            raise FileNotFoundError(f"Persisted inverted index does not exist: {self.path}")
        self._connection = sqlite3.connect(f"{self.path.as_uri()}?mode=ro", uri=True)
        self._connection.row_factory = sqlite3.Row
        version_row = self._connection.execute(
            "SELECT value FROM index_metadata WHERE key = 'schema_version'"
        ).fetchone()
        if version_row is None or int(version_row["value"]) != INDEX_SCHEMA_VERSION:
            self.close()
            raise ValueError("Unsupported or invalid inverted-index schema version.")

    def close(self) -> None:
        connection = getattr(self, "_connection", None)
        if connection is not None:
            connection.close()
            self._connection = None

    def __enter__(self) -> "InvertedIndex":
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    @property
    def collection_statistics(self) -> dict[str, int | float]:
        rows = self._connection.execute("SELECT key, value_json FROM collection_statistics")
        return {row["key"]: json.loads(row["value_json"]) for row in rows}

    def term_statistics(self, term: str) -> dict[str, int] | None:
        row = self._connection.execute(
            """SELECT document_frequency, title_document_frequency, content_document_frequency,
                      collection_frequency_title, collection_frequency_content
               FROM term_statistics WHERE term = ?""",
            (term.casefold(),),
        ).fetchone()
        if row is None:
            return None
        return {key: row[key] for key in row.keys()}

    def title_postings(self, term: str) -> list[dict[str, int | str]]:
        rows = self._connection.execute(
            "SELECT doc_id, term_frequency FROM title_postings WHERE term = ? ORDER BY doc_id",
            (term.casefold(),),
        )
        return [{key: row[key] for key in row.keys()} for row in rows]

    def content_postings(self, term: str) -> list[dict[str, int | str]]:
        rows = self._connection.execute(
            "SELECT doc_id, term_frequency FROM content_postings WHERE term = ? ORDER BY doc_id",
            (term.casefold(),),
        )
        return [{key: row[key] for key in row.keys()} for row in rows]

    def document_term_frequencies(self, doc_id: str, field: str) -> dict[str, int]:
        """Return one document's term frequencies for the selected field."""
        tables = {"title": "title_postings", "content": "content_postings"}
        if field not in tables:
            raise ValueError("field must be either 'title' or 'content'.")
        rows = self._connection.execute(
            f"SELECT term, term_frequency FROM {tables[field]} WHERE doc_id = ? ORDER BY term",
            (doc_id,),
        )
        return {row["term"]: row["term_frequency"] for row in rows}

    def document_term_statistics(self, doc_id: str, field: str) -> dict[str, dict[str, int]]:
        """Return a document field's term frequencies and corpus DFs in one query."""
        tables = {"title": "title_postings", "content": "content_postings"}
        if field not in tables:
            raise ValueError("field must be either 'title' or 'content'.")
        rows = self._connection.execute(
            f"""SELECT postings.term, postings.term_frequency, term_statistics.document_frequency
                FROM {tables[field]} AS postings
                JOIN term_statistics ON term_statistics.term = postings.term
                WHERE postings.doc_id = ? ORDER BY postings.term""",
            (doc_id,),
        )
        return {
            row["term"]: {
                "term_frequency": row["term_frequency"],
                "document_frequency": row["document_frequency"],
            }
            for row in rows
        }

    def document(self, doc_id: str) -> dict[str, Any] | None:
        row = self._connection.execute(
            """SELECT doc_id, source_row_number, title, published_at, url, source,
                      title_length, content_length
               FROM documents WHERE doc_id = ?""",
            (doc_id,),
        ).fetchone()
        return None if row is None else {key: row[key] for key in row.keys()}

    def all_doc_ids(self) -> set[str]:
        """Return the document ID universe used to evaluate unary NOT."""
        return {row[0] for row in self._connection.execute("SELECT doc_id FROM documents")}

    def iter_terms(self) -> Iterator[str]:
        rows = self._connection.execute("SELECT term FROM term_statistics ORDER BY term")
        for row in rows:
            yield row["term"]
