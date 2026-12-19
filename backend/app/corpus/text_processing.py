"""English text normalization and spaCy lemmatization for retrieval tokens."""

from __future__ import annotations

import html
import re
import unicodedata
from collections import deque
from dataclasses import dataclass
from typing import Any, Iterable, Iterator

LANGUAGE = "English"
SPACY_MODEL = "en_core_web_sm"

# Preserve these terms if a spaCy stop-word list marks them as stop words.
PROTECTED_STOP_WORDS = {
    "no", "not", "nor", "never", "without", "cannot", "n't",
    "computer", "system", "data", "software", "technology", "security", "network",
}

# These technical names contain punctuation that ordinary tokenization may split.
_TECH_TERM_PATTERN = re.compile(r"(?i)(?<![\w])(?:c\+\+|c#|\.net|node\.js)(?![\w])")
_URL_PATTERN = re.compile(r"(?i)\bhttps?://\S+")
_HTML_TAG_PATTERN = re.compile(r"<[^>]*>")
_CONTROL_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True)
class ProcessedText:
    """Retrieval representation; the original article text is not modified."""

    tokens: tuple[str, ...]

    @property
    def normalized_text(self) -> str:
        return " ".join(self.tokens)


def load_english_pipeline() -> Any:
    """Load spaCy's POS-aware English lemmatization pipeline.

    Install the model once with:
    ``python -m spacy download en_core_web_sm``.
    """
    try:
        import spacy
    except ImportError as exc:
        raise RuntimeError("spaCy is required; install project requirements first.") from exc

    try:
        pipeline = spacy.load(SPACY_MODEL, disable=["parser", "ner"])
    except OSError as exc:
        raise RuntimeError(
            f"spaCy model {SPACY_MODEL!r} is missing. Install it with "
            f"'python -m spacy download {SPACY_MODEL}'."
        ) from exc
    if "lemmatizer" not in pipeline.pipe_names:
        raise RuntimeError(f"The spaCy pipeline {SPACY_MODEL!r} has no lemmatizer.")
    return pipeline


def _prepare_text(text: str) -> tuple[str, dict[str, str]]:
    """Clean markup/noise and mask punctuation-sensitive technical terms."""
    cleaned = unicodedata.normalize("NFKC", html.unescape(text))
    cleaned = _HTML_TAG_PATTERN.sub(" ", cleaned)
    cleaned = _URL_PATTERN.sub(" ", cleaned)
    cleaned = _CONTROL_PATTERN.sub(" ", cleaned)
    protected: dict[str, str] = {}

    def mask_technical_term(match: re.Match[str]) -> str:
        placeholder = f"techtermplaceholder{len(protected)}token"
        protected[placeholder] = match.group(0).casefold()
        return f" {placeholder} "

    cleaned = _TECH_TERM_PATTERN.sub(mask_technical_term, cleaned)
    return " ".join(cleaned.split()), protected


def _tokens_from_doc(doc: Any, protected_terms: dict[str, str], stop_words: set[str]) -> tuple[str, ...]:
    tokens: list[str] = []
    for token in doc:
        if token.is_space or token.is_punct:
            continue

        surface = token.text.casefold()
        if surface in protected_terms:
            tokens.append(protected_terms[surface])
            continue

        lemma = (token.lemma_ or token.text).casefold().strip()
        if not lemma or not any(character.isalnum() for character in lemma):
            continue

        # Remove spaCy's common English stop words, but keep negation and
        # technology terms because they can change query meaning or relevance.
        if (token.is_stop or lemma in stop_words) and surface not in PROTECTED_STOP_WORDS and lemma not in PROTECTED_STOP_WORDS:
            continue
        tokens.append(lemma)
    return tuple(tokens)


def process_texts(
    texts: Iterable[str],
    pipeline: Any,
    *,
    batch_size: int = 128,
) -> Iterator[ProcessedText]:
    """Normalize, tokenize, and lemmatize texts with one shared pipeline.

    Use this function for article text and queries so both receive identical
    processing. HTML, URLs, control characters, and punctuation-only tokens are
    excluded from retrieval tokens; the caller's original text remains intact.
    """
    if batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    if "lemmatizer" not in pipeline.pipe_names:
        raise ValueError("The provided spaCy pipeline must include a lemmatizer.")

    stop_words = set(pipeline.Defaults.stop_words) - PROTECTED_STOP_WORDS
    pending_mappings: deque[dict[str, str]] = deque()

    def prepared_inputs() -> Iterator[str]:
        for text in texts:
            if not isinstance(text, str):
                raise TypeError("process_texts expects strings; handle missing article text before calling it.")
            prepared, protected = _prepare_text(text)
            pending_mappings.append(protected)
            yield prepared

    for doc in pipeline.pipe(prepared_inputs(), batch_size=batch_size):
        protected = pending_mappings.popleft()
        yield ProcessedText(_tokens_from_doc(doc, protected, stop_words))


def process_text(text: str, pipeline: Any) -> ProcessedText:
    """Process one article or query using the same retrieval normalization."""
    return next(process_texts([text], pipeline))
