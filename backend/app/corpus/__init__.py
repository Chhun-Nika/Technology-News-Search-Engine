"""Shared corpus loading and validation functions."""

from .loader import (
    NORMALIZED_SCHEMA,
    ArticleRecord,
    CorpusLoadError,
    CorpusLoadReport,
    ValidationIssue,
    load_articles,
)
from .text_processing import ProcessedText, load_english_pipeline, process_text, process_texts

__all__ = [
    "NORMALIZED_SCHEMA",
    "ArticleRecord",
    "CorpusLoadError",
    "CorpusLoadReport",
    "ValidationIssue",
    "load_articles",
    "ProcessedText",
    "load_english_pipeline",
    "process_text",
    "process_texts",
]
