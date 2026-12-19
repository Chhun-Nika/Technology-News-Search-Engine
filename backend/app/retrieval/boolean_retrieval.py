"""Boolean retrieval over the persisted title and content inverted indexes."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.app.corpus import load_english_pipeline, process_text
from backend.app.indexing.inverted_index import DEFAULT_CORPUS_PATH, DEFAULT_INDEX_PATH, InvertedIndex
from .results import RetrievalResponse, SearchResult

DEFAULT_PROCESSED_CORPUS_PATH = DEFAULT_CORPUS_PATH
_QUERY_TOKEN_PATTERN = re.compile(r'"[^"\n]*"|\(|\)|\bAND\b|\bOR\b|\bNOT\b|[^\s()]+', re.IGNORECASE)


class BooleanQueryError(ValueError):
    """Raised when a Boolean query is empty or malformed."""


class BooleanRetrievalError(ValueError):
    """Raised when the processed corpus and persisted index do not agree."""


BooleanSearchResponse = RetrievalResponse


@dataclass(frozen=True)
class _QueryToken:
    kind: str
    value: str


def _lex_query(query: str) -> list[_QueryToken]:
    tokens: list[_QueryToken] = []
    for match in _QUERY_TOKEN_PATTERN.finditer(query):
        value = match.group(0)
        if value.startswith('"') or value.endswith('"'):
            if not (value.startswith('"') and value.endswith('"')):
                raise BooleanQueryError("Unclosed quote in query.")
            tokens.append(_QueryToken("TERM", value[1:-1]))
        elif value == "(":
            tokens.append(_QueryToken("LPAREN", value))
        elif value == ")":
            tokens.append(_QueryToken("RPAREN", value))
        elif value.upper() in {"AND", "OR", "NOT"}:
            tokens.append(_QueryToken(value.upper(), value.upper()))
        else:
            tokens.append(_QueryToken("TERM", value))
    if not tokens:
        raise BooleanQueryError("Query cannot be empty.")
    return tokens


class _BooleanParser:
    def __init__(self, tokens: list[_QueryToken], evaluate_term: Any, document_universe: set[str]) -> None:
        self.tokens = tokens
        self.evaluate_term = evaluate_term
        self.document_universe = document_universe
        self.position = 0

    def _current(self) -> _QueryToken | None:
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def _accept(self, kind: str) -> bool:
        if self._current() is not None and self._current().kind == kind:
            self.position += 1
            return True
        return False

    def parse(self) -> set[str]:
        result = self._parse_or()
        if self._current() is not None:
            token = self._current()
            if token.kind == "RPAREN":
                raise BooleanQueryError("Unmatched closing parenthesis.")
            if token.kind == "TERM" or token.kind == "LPAREN":
                raise BooleanQueryError("Expected AND or OR between query terms.")
            raise BooleanQueryError(f"Unexpected operator {token.value!r}.")
        return result

    def _parse_or(self) -> set[str]:
        result = self._parse_and()
        while self._accept("OR"):
            result |= self._parse_and()
        return result

    def _parse_and(self) -> set[str]:
        result = self._parse_unary()
        while self._accept("AND"):
            result &= self._parse_unary()
        return result

    def _parse_unary(self) -> set[str]:
        if self._accept("NOT"):
            return self.document_universe - self._parse_unary()
        return self._parse_primary()

    def _parse_primary(self) -> set[str]:
        if self._accept("LPAREN"):
            if self._current() is not None and self._current().kind == "RPAREN":
                raise BooleanQueryError("Empty parentheses are not a valid query expression.")
            result = self._parse_or()
            if not self._accept("RPAREN"):
                raise BooleanQueryError("Unclosed parenthesis in query.")
            return result
        token = self._current()
        if token is None:
            raise BooleanQueryError("Query ends where a search term is required.")
        if token.kind != "TERM":
            if token.kind == "RPAREN":
                raise BooleanQueryError("Missing search term before closing parenthesis.")
            raise BooleanQueryError(f"Operator {token.value!r} must follow a search term.")
        self.position += 1
        return self.evaluate_term(token.value)


class BooleanRetriever:
    """Evaluate AND/OR/NOT expressions and return matching prepared articles.

    Terms match if they occur in either title or content. Multiword quoted
    operands require all normalized terms to occur in the same document, but
    do not enforce phrase order because the index stores no token positions.
    """

    def __init__(
        self,
        index_path: str | Path = DEFAULT_INDEX_PATH,
        corpus_path: str | Path = DEFAULT_PROCESSED_CORPUS_PATH,
        *,
        pipeline: Any | None = None,
    ) -> None:
        self.index = InvertedIndex(index_path)
        try:
            self._articles = self._load_articles(Path(corpus_path).expanduser().resolve())
            self._document_universe = self.index.all_doc_ids()
            missing = self._document_universe - self._articles.keys()
            extra = self._articles.keys() - self._document_universe
            if missing or extra:
                raise BooleanRetrievalError(
                    f"Processed corpus/index mismatch: {len(missing)} indexed IDs lack article records; "
                    f"{len(extra)} corpus records are absent from the index. Rebuild the index."
                )
            self.pipeline = pipeline if pipeline is not None else load_english_pipeline()
        except Exception:
            self.index.close()
            raise

    @staticmethod
    def _load_articles(corpus_path: Path) -> dict[str, dict[str, Any]]:
        if not corpus_path.is_file():
            raise FileNotFoundError(f"Processed article corpus does not exist: {corpus_path}")
        articles: dict[str, dict[str, Any]] = {}
        with corpus_path.open("r", encoding="utf-8") as corpus_file:
            for line_number, line in enumerate(corpus_file, start=1):
                if not line.strip():
                    continue
                try:
                    article = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise BooleanRetrievalError(f"Invalid JSON in processed corpus line {line_number}.") from exc
                doc_id = article.get("doc_id") if isinstance(article, dict) else None
                if not isinstance(doc_id, str) or not doc_id:
                    raise BooleanRetrievalError(f"Processed corpus line {line_number} has no valid doc_id.")
                if doc_id in articles:
                    raise BooleanRetrievalError(f"Processed corpus contains duplicate doc_id {doc_id!r}.")
                # Query results need source fields/body, not the large derived token arrays.
                article.pop("title_tokens", None)
                article.pop("content_tokens", None)
                articles[doc_id] = article
        return articles

    def close(self) -> None:
        self.index.close()

    def article_record(self, doc_id: str) -> dict[str, Any] | None:
        """Return a copy of a prepared article record by indexed document ID."""
        article = self._articles.get(doc_id)
        return None if article is None else dict(article)

    def __enter__(self) -> "BooleanRetriever":
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.close()

    def _term_documents(self, text: str, cache: dict[str, set[str]]) -> set[str]:
        normalized_terms = process_text(text, self.pipeline).tokens
        if not normalized_terms:
            raise BooleanQueryError(f"Search term {text!r} contains no searchable tokens after preprocessing.")
        matching_documents = set(self._document_universe)
        for term in normalized_terms:
            if term not in cache:
                title_ids = {posting["doc_id"] for posting in self.index.title_postings(term)}
                content_ids = {posting["doc_id"] for posting in self.index.content_postings(term)}
                cache[term] = title_ids | content_ids
            matching_documents.intersection_update(cache[term])
        return matching_documents

    def search(self, query: str) -> RetrievalResponse:
        """Run an unranked Boolean query using NOT > AND > OR precedence."""
        if not isinstance(query, str) or not query.strip():
            raise BooleanQueryError("Query cannot be empty.")
        cache: dict[str, set[str]] = {}
        parser = _BooleanParser(
            _lex_query(query),
            lambda term: self._term_documents(term, cache),
            self._document_universe,
        )
        doc_ids = tuple(sorted(parser.parse()))
        results = tuple(
            SearchResult(doc_id=doc_id, article=dict(self._articles[doc_id]))
            for doc_id in doc_ids
        )
        return RetrievalResponse(query=query, results=results)
