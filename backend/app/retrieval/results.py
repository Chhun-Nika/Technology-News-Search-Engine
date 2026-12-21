"""Common result structures shared by retrieval methods."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SearchResult:
    """One article returned by a retrieval method."""

    doc_id: str
    article: dict[str, Any]
    score: float | None = None
    score_components: dict[str, float] | None = None
    evidence: str | None = None


@dataclass(frozen=True)
class RetrievalResponse:
    """Common response shape for ranked and unranked retrieval methods."""

    query: str
    results: tuple[SearchResult, ...]

    @property
    def doc_ids(self) -> tuple[str, ...]:
        return tuple(result.doc_id for result in self.results)

    @property
    def articles(self) -> tuple[dict[str, Any], ...]:
        return tuple(result.article for result in self.results)
