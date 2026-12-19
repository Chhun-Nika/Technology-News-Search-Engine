"""Sentence-aware passage chunking for dense article retrieval."""

from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache
from typing import Any

DEFAULT_CHUNK_TOKENS = 400
DEFAULT_OVERLAP_TOKENS = 50


def _token_ids(tokenizer: Any, text: str) -> list[int]:
    """Return tokens without truncation, even for text that must be split.

    Hugging Face tokenizers warn when the text being measured exceeds the
    model's input limit. That warning is misleading here: long sentences are
    measured first and split into smaller windows before model inference.
    Temporarily raise the tokenizer's warning threshold while counting, then
    restore it so the SentenceTransformer model retains its real limit.
    """
    original_limit = getattr(tokenizer, "model_max_length", None)
    if isinstance(original_limit, int) and original_limit < 1_000_000_000:
        tokenizer.model_max_length = 1_000_000_000
    try:
        encoded = tokenizer(text, add_special_tokens=False, truncation=False)
        return encoded["input_ids"]
    finally:
        if isinstance(original_limit, int):
            tokenizer.model_max_length = original_limit


def _join_sentences(sentences: list[str]) -> str:
    return " ".join(sentence.strip() for sentence in sentences if sentence.strip())


@lru_cache(maxsize=1)
def _sentence_pipeline() -> Any:
    """Create and reuse a lightweight English sentence segmenter."""
    try:
        import spacy
    except ImportError as exc:
        raise RuntimeError("spaCy is required for sentence-aware passage chunking.") from exc

    pipeline = spacy.blank("en")
    pipeline.add_pipe("sentencizer")
    return pipeline


def _split_long_sentence(
    sentence: str,
    tokenizer: Any,
    *,
    max_tokens: int,
    overlap_tokens: int,
) -> Iterator[str]:
    """Split an overlong sentence into decoded tokenizer windows."""
    token_ids = _token_ids(tokenizer, sentence)
    start = 0
    while start < len(token_ids):
        end = min(start + max_tokens, len(token_ids))
        chunk = tokenizer.decode(
            token_ids[start:end],
            skip_special_tokens=True,
            clean_up_tokenization_spaces=True,
        ).strip()
        if chunk:
            yield chunk
        if end == len(token_ids):
            break
        start = max(start + 1, end - overlap_tokens)


def _trailing_overlap(sentences: list[str], tokenizer: Any, overlap_tokens: int) -> list[str]:
    """Keep the longest whole-sentence suffix within the overlap budget."""
    overlap: list[str] = []
    for sentence in reversed(sentences):
        candidate = [sentence, *overlap]
        if len(_token_ids(tokenizer, _join_sentences(candidate))) > overlap_tokens:
            break
        overlap = candidate
    return overlap


def sentence_chunks(
    text: str,
    tokenizer: Any,
    *,
    max_tokens: int = DEFAULT_CHUNK_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> Iterator[str]:
    """Yield sentence-aligned passages, falling back to token windows if needed.

    Token counts use the selected embedding model's tokenizer. Whole sentences
    are retained when they fit; a single sentence longer than ``max_tokens`` is
    split into overlapping tokenizer windows.
    """
    if max_tokens < 1:
        raise ValueError("max_tokens must be positive")
    if overlap_tokens < 0 or overlap_tokens >= max_tokens:
        raise ValueError("overlap_tokens must be non-negative and smaller than max_tokens")
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    sentences = [sentence.text.strip() for sentence in _sentence_pipeline()(text).sents if sentence.text.strip()]
    if not sentences and text.strip():
        sentences = [text.strip()]

    current: list[str] = []
    for sentence in sentences:
        sentence_tokens = len(_token_ids(tokenizer, sentence))
        if sentence_tokens > max_tokens:
            if current:
                yield _join_sentences(current)
                current = []
            yield from _split_long_sentence(
                sentence,
                tokenizer,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
            )
            continue

        candidate = [*current, sentence]
        if not current or len(_token_ids(tokenizer, _join_sentences(candidate))) <= max_tokens:
            current = candidate
            continue

        yield _join_sentences(current)
        current = [*_trailing_overlap(current, tokenizer, overlap_tokens), sentence]
        while len(_token_ids(tokenizer, _join_sentences(current))) > max_tokens and len(current) > 1:
            current.pop(0)

    if current:
        yield _join_sentences(current)
