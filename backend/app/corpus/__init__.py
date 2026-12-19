"""Shared corpus loading and validation functions."""

from .loader import (
    NORMALIZED_SCHEMA,
    ArticleRecord,
    CorpusLoadError,
    CorpusLoadReport,
    ValidationIssue,
    load_articles,
)
from .duplicate_handling import DuplicateFlag, DuplicateReport, handle_duplicates
from .text_processing import ProcessedText, load_english_pipeline, process_text, process_texts

__all__ = [
    "NORMALIZED_SCHEMA",
    "ArticleRecord",
    "CorpusLoadError",
    "CorpusLoadReport",
    "ValidationIssue",
    "load_articles",
    "DuplicateFlag",
    "DuplicateReport",
    "handle_duplicates",
    "ProcessedText",
    "load_english_pipeline",
    "process_text",
    "process_texts",
]
