"""Shared corpus loading and validation functions."""

from .loader import (
    NORMALIZED_SCHEMA,
    ArticleRecord,
    CorpusLoadError,
    CorpusLoadReport,
    ValidationIssue,
    load_articles,
)

__all__ = [
    "NORMALIZED_SCHEMA",
    "ArticleRecord",
    "CorpusLoadError",
    "CorpusLoadReport",
    "ValidationIssue",
    "load_articles",
]
