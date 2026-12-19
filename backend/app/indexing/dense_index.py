"""Build separate persistent Chroma indexes for article titles and passages."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CORPUS_PATH = PROJECT_ROOT / "data" / "processed" / "techcrunch_articles.jsonl"
DEFAULT_INDEX_DIR = PROJECT_ROOT / "data" / "indexes" / "chroma"
DEFAULT_MODEL_NAME = "BAAI/bge-small-en-v1.5"
TITLE_COLLECTION = "article_titles"
CONTENT_COLLECTION = "article_content_passages"
INDEX_DIMENSION = 384
INDEX_MAX_SEQUENCE_TOKENS = 512

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.indexing.chunking import (  # noqa: E402
    DEFAULT_CHUNK_TOKENS,
    DEFAULT_OVERLAP_TOKENS,
    sentence_chunks,
)


@dataclass(frozen=True)
class DenseIndexBuildReport:
    """Counts and locations produced by a dense index build."""

    articles: int
    title_vectors: int
    content_passage_vectors: int
    index_dir: Path
    title_collection: str
    content_collection: str
    manifest_path: Path


def _read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """Yield and validate normalized article objects from a JSONL corpus."""
    if not path.is_file():
        raise FileNotFoundError(f"Processed corpus JSONL does not exist: {path}")
    seen_doc_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as corpus_file:
        for line_number, line in enumerate(corpus_file, start=1):
            if not line.strip():
                continue
            try:
                article = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on corpus line {line_number}: {exc}") from exc
            if not isinstance(article, dict):
                raise ValueError(f"Corpus line {line_number} must contain a JSON object.")
            for field in ("doc_id", "title", "content"):
                if not isinstance(article.get(field), str) or not article[field].strip():
                    raise ValueError(f"Corpus line {line_number} has a missing or blank {field!r}.")
            doc_id = article["doc_id"]
            if doc_id in seen_doc_ids:
                raise ValueError(f"Duplicate doc_id {doc_id!r} found on corpus line {line_number}.")
            seen_doc_ids.add(doc_id)
            yield article


def _validate_corpus(path: Path) -> int:
    """Complete a validation pass before replacing any existing collections."""
    return sum(1 for _ in _read_jsonl(path))


def _encode_documents(model: Any, texts: list[str], batch_size: int) -> list[list[float]]:
    """Encode text with the selected model and return Chroma-ready vectors."""
    vectors = model.encode_document(
        texts,
        # BGE expects unprompted document text; query instructions are applied
        # separately by the query encoder. Passing an explicit empty prompt
        # prevents SentenceTransformer defaults from exceeding our token guard.
        prompt="",
        batch_size=batch_size,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    if vectors.ndim != 2 or vectors.shape[1] != INDEX_DIMENSION:
        raise ValueError(
            f"Expected {INDEX_DIMENSION}-dimensional embeddings; received shape {vectors.shape}."
        )
    return vectors.tolist()


def _token_count(tokenizer: Any, text: str, prompt: str) -> int:
    encoded = tokenizer(prompt + text, add_special_tokens=True, truncation=False)
    return len(encoded["input_ids"])


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8", newline="\n") as output_file:
        json.dump(payload, output_file, ensure_ascii=False, indent=2)
        output_file.write("\n")
    temporary_path.replace(path)


def build_dense_index(
    corpus_path: str | Path = DEFAULT_CORPUS_PATH,
    index_dir: str | Path = DEFAULT_INDEX_DIR,
    *,
    model_name: str = DEFAULT_MODEL_NAME,
    batch_size: int = 32,
    chunk_tokens: int = DEFAULT_CHUNK_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> DenseIndexBuildReport:
    """Embed article titles and content passages into two Chroma collections."""
    corpus_path = Path(corpus_path).expanduser().resolve()
    index_dir = Path(index_dir).expanduser().resolve()
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    if chunk_tokens < 1 or chunk_tokens >= INDEX_MAX_SEQUENCE_TOKENS:
        raise ValueError(f"chunk_tokens must be between 1 and {INDEX_MAX_SEQUENCE_TOKENS - 1}")
    if overlap_tokens < 0 or overlap_tokens >= chunk_tokens:
        raise ValueError("overlap_tokens must be non-negative and smaller than chunk_tokens")

    article_count = _validate_corpus(corpus_path)
    if article_count == 0:
        raise ValueError(f"Processed corpus is empty: {corpus_path}")

    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError(
            "Dense indexing requires chromadb and sentence-transformers. "
            "Install project dependencies with python -m pip install -r requirements.txt."
        ) from exc

    model = SentenceTransformer(model_name)
    model.max_seq_length = INDEX_MAX_SEQUENCE_TOKENS
    tokenizer = model.tokenizer
    try:
        model_revision = model[0].auto_model.config._commit_hash
    except (AttributeError, IndexError):
        model_revision = None

    index_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(index_dir))
    existing = {collection.name for collection in client.list_collections()}
    for collection_name in (TITLE_COLLECTION, CONTENT_COLLECTION):
        if collection_name in existing:
            client.delete_collection(collection_name)

    collection_metadata = {
        "embedding_model": model_name,
        "model_revision": model_revision or "unknown",
        "embedding_dimension": INDEX_DIMENSION,
        "distance_metric": "cosine",
        "normalized_embeddings": True,
    }
    title_collection = client.create_collection(
        TITLE_COLLECTION,
        metadata={**collection_metadata, "field": "title"},
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,
    )
    content_collection = client.create_collection(
        CONTENT_COLLECTION,
        metadata={
            **collection_metadata,
            "field": "content",
            "chunk_tokens": chunk_tokens,
            "overlap_tokens": overlap_tokens,
        },
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,
    )

    title_texts: list[str] = []
    title_ids: list[str] = []
    title_metadata: list[dict[str, Any]] = []
    title_vector_count = 0
    content_texts: list[str] = []
    content_ids: list[str] = []
    content_metadata: list[dict[str, Any]] = []
    content_vector_count = 0

    def flush_titles() -> None:
        nonlocal title_vector_count
        if not title_texts:
            return
        title_collection.add(
            ids=title_ids,
            embeddings=_encode_documents(model, title_texts, batch_size),
            metadatas=title_metadata,
        )
        title_vector_count += len(title_ids)
        title_texts.clear()
        title_ids.clear()
        title_metadata.clear()

    def flush_content() -> None:
        nonlocal content_vector_count
        if not content_texts:
            return
        content_collection.add(
            ids=content_ids,
            embeddings=_encode_documents(model, content_texts, batch_size),
            metadatas=content_metadata,
        )
        content_vector_count += len(content_ids)
        content_texts.clear()
        content_ids.clear()
        content_metadata.clear()

    for article in _read_jsonl(corpus_path):
        title_text = article["title"].strip()
        if _token_count(tokenizer, title_text, "") > model.max_seq_length:
            raise ValueError(f"Title exceeds the BGE input limit for doc_id {article['doc_id']!r}.")
        title_texts.append(title_text)
        title_ids.append(f"title:{article['doc_id']}")
        title_metadata.append({"doc_id": article["doc_id"], "field": "title"})
        if len(title_texts) >= batch_size:
            flush_titles()

        for passage_index, passage in enumerate(
            sentence_chunks(
                article["content"],
                tokenizer,
                max_tokens=chunk_tokens,
                overlap_tokens=overlap_tokens,
            )
        ):
            if _token_count(tokenizer, passage, "") > model.max_seq_length:
                raise ValueError(
                    f"Passage exceeds the BGE input limit for doc_id {article['doc_id']!r}, "
                    f"passage {passage_index}."
                )
            content_texts.append(passage)
            content_ids.append(f"content:{article['doc_id']}:{passage_index}")
            content_metadata.append(
                {"doc_id": article["doc_id"], "field": "content", "passage_index": passage_index}
            )
            if len(content_texts) >= batch_size:
                flush_content()

    flush_titles()
    flush_content()

    manifest_path = index_dir / "dense-index-manifest.json"
    _atomic_write_json(
        manifest_path,
        {
            "corpus_path": str(corpus_path),
            "articles": article_count,
            "title_vectors": title_vector_count,
            "content_passage_vectors": content_vector_count,
            "embedding_model": model_name,
            "model_revision": model_revision,
            "embedding_dimension": INDEX_DIMENSION,
            "max_sequence_tokens": model.max_seq_length,
            "distance_metric": "cosine",
            "normalized_embeddings": True,
            "chunk_tokens": chunk_tokens,
            "overlap_tokens": overlap_tokens,
            "title_collection": TITLE_COLLECTION,
            "content_collection": CONTENT_COLLECTION,
        },
    )
    return DenseIndexBuildReport(
        articles=article_count,
        title_vectors=title_vector_count,
        content_passage_vectors=content_vector_count,
        index_dir=index_dir,
        title_collection=TITLE_COLLECTION,
        content_collection=CONTENT_COLLECTION,
        manifest_path=manifest_path,
    )
