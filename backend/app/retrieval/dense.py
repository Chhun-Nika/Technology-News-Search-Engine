"""Query-time dense retrieval over separate title and content Chroma collections."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.indexing.chunking import sentence_chunks  # noqa: E402
from backend.app.indexing.dense_index import (  # noqa: E402
    CONTENT_COLLECTION,
    DEFAULT_CORPUS_PATH,
    DEFAULT_INDEX_DIR,
    DEFAULT_MODEL_NAME,
    INDEX_DIMENSION,
    INDEX_MAX_SEQUENCE_TOKENS,
    TITLE_COLLECTION,
)

QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
DEFAULT_RRF_K = 60
DEFAULT_TITLE_CANDIDATES = 100
DEFAULT_CONTENT_CANDIDATES = 500


class DenseRetrievalError(RuntimeError):
    """Raised when the dense index or query results violate the retrieval contract."""


@dataclass(frozen=True)
class DenseSearchResult:
    """An article result with title/content ranks and its best matching passage."""

    doc_id: str
    rank: int
    score: float
    article: dict[str, Any]
    title_rank: int | None
    content_rank: int | None
    passage_index: int | None
    passage_text: str | None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly result for APIs, CLI output, or RAG callers."""
        snippet_source = self.passage_text or self.article["content"]
        return {
            "doc_id": self.doc_id,
            "rank": self.rank,
            "score": self.score,
            "title_rank": self.title_rank,
            "content_rank": self.content_rank,
            "passage_index": self.passage_index,
            "snippet": snippet_source[:320].strip(),
            "title": self.article["title"],
            "source": self.article["source"],
            "published_at": self.article.get("published_at"),
            "url": self.article.get("url"),
        }


def _load_articles(corpus_path: Path) -> dict[str, dict[str, Any]]:
    """Load canonical JSONL article records without lexical-only token arrays."""
    if not corpus_path.is_file():
        raise FileNotFoundError(f"Processed corpus JSONL does not exist: {corpus_path}")

    articles: dict[str, dict[str, Any]] = {}
    with corpus_path.open("r", encoding="utf-8") as corpus_file:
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
            if doc_id in articles:
                raise ValueError(f"Duplicate doc_id {doc_id!r} found on corpus line {line_number}.")
            article.pop("title_tokens", None)
            article.pop("content_tokens", None)
            articles[doc_id] = article
    return articles


class DenseRetriever:
    """Search title and content vectors, then fuse their article rankings with weighted RRF."""

    def __init__(
        self,
        index_dir: str | Path = DEFAULT_INDEX_DIR,
        corpus_path: str | Path = DEFAULT_CORPUS_PATH,
        *,
        model_name: str = DEFAULT_MODEL_NAME,
        title_weight: float = 2.0,
        content_weight: float = 1.0,
        rrf_k: int = DEFAULT_RRF_K,
        title_candidates: int = DEFAULT_TITLE_CANDIDATES,
        content_candidates: int = DEFAULT_CONTENT_CANDIDATES,
    ) -> None:
        self.index_dir = Path(index_dir).expanduser().resolve()
        self.corpus_path = Path(corpus_path).expanduser().resolve()
        if not self.index_dir.is_dir():
            raise FileNotFoundError(f"Dense Chroma index does not exist: {self.index_dir}")
        if title_weight < 0 or content_weight < 0 or title_weight + content_weight == 0:
            raise ValueError("RRF weights must be non-negative and at least one must be positive.")
        if rrf_k < 1:
            raise ValueError("rrf_k must be positive.")
        if title_candidates < 1 or content_candidates < 1:
            raise ValueError("Candidate limits must be positive.")

        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "Dense retrieval requires chromadb and sentence-transformers. "
                "Install project dependencies with python -m pip install -r requirements.txt."
            ) from exc

        self.articles = _load_articles(self.corpus_path)
        self.model = SentenceTransformer(model_name)
        self.model.max_seq_length = INDEX_MAX_SEQUENCE_TOKENS
        self.tokenizer = self.model.tokenizer
        self.chunk_tokens = 400
        self.overlap_tokens = 50
        self._passage_cache: dict[str, tuple[str, ...]] = {}
        self.title_weight = title_weight
        self.content_weight = content_weight
        self.rrf_k = rrf_k
        self.title_candidates = title_candidates
        self.content_candidates = content_candidates

        try:
            self.client = chromadb.PersistentClient(path=str(self.index_dir))
            self.title_collection = self.client.get_collection(TITLE_COLLECTION)
            self.content_collection = self.client.get_collection(CONTENT_COLLECTION)
        except Exception as exc:
            raise DenseRetrievalError(
                f"Could not open dense Chroma collections in {self.index_dir}: {exc}"
            ) from exc

        for collection, field in (
            (self.title_collection, "title"),
            (self.content_collection, "content"),
        ):
            metadata = collection.metadata or {}
            if metadata.get("embedding_model") != model_name:
                raise DenseRetrievalError(
                    f"The {field} collection uses model {metadata.get('embedding_model')!r}, "
                    f"but this retriever was configured for {model_name!r}. Rebuild the index."
                )
            if metadata.get("embedding_dimension") != INDEX_DIMENSION:
                raise DenseRetrievalError(
                    f"The {field} collection metadata does not match the expected "
                    f"{INDEX_DIMENSION}-dimension embedding model."
                )

        content_metadata = self.content_collection.metadata or {}
        self.chunk_tokens = int(content_metadata.get("chunk_tokens", self.chunk_tokens))
        self.overlap_tokens = int(content_metadata.get("overlap_tokens", self.overlap_tokens))

    def _embed_query(self, query: str) -> list[float]:
        """Encode a short search query using BGE's retrieval instruction."""
        original_limit = self.tokenizer.model_max_length
        self.tokenizer.model_max_length = 1_000_000_000
        try:
            query_tokens = self.tokenizer(
                QUERY_INSTRUCTION + query,
                add_special_tokens=True,
                truncation=False,
            )["input_ids"]
        finally:
            self.tokenizer.model_max_length = original_limit
        if len(query_tokens) > INDEX_MAX_SEQUENCE_TOKENS:
            raise ValueError(
                f"Query is too long for BGE ({len(query_tokens)} tokens; "
                f"maximum is {INDEX_MAX_SEQUENCE_TOKENS}). Shorten the query."
            )

        vectors = self.model.encode_query(
            [query],
            prompt=QUERY_INSTRUCTION,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        if vectors.ndim != 2 or vectors.shape != (1, INDEX_DIMENSION):
            raise DenseRetrievalError(
                f"Expected a (1, {INDEX_DIMENSION}) query vector; received shape {vectors.shape}."
            )
        return vectors[0].tolist()

    def _content_passages(self, doc_id: str) -> tuple[str, ...]:
        """Recreate a matching article's passages on demand from canonical JSONL text."""
        cached = self._passage_cache.get(doc_id)
        if cached is not None:
            return cached
        article = self.articles.get(doc_id)
        if article is None:
            raise DenseRetrievalError(f"Index returned doc_id {doc_id!r}, which is absent from JSONL.")
        passages = tuple(
            sentence_chunks(
                article["content"],
                self.tokenizer,
                max_tokens=self.chunk_tokens,
                overlap_tokens=self.overlap_tokens,
            )
        )
        self._passage_cache[doc_id] = passages
        return passages

    def search(self, query: str, *, top_k: int = 10) -> list[DenseSearchResult]:
        """Search both field collections and return articles ranked by weighted RRF."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")
        if top_k < 1:
            raise ValueError("top_k must be positive.")

        query_vector = self._embed_query(query.strip())
        title_count = min(self.title_candidates, self.title_collection.count())
        content_count = min(self.content_candidates, self.content_collection.count())
        title_hits = self.title_collection.query(
            query_embeddings=[query_vector],
            n_results=title_count,
            include=["metadatas"],
        ) if title_count else {"metadatas": [[]]}
        content_hits = self.content_collection.query(
            query_embeddings=[query_vector],
            n_results=content_count,
            include=["metadatas"],
        ) if content_count else {"metadatas": [[]]}

        title_ranks: dict[str, int] = {}
        for rank, metadata in enumerate(title_hits["metadatas"][0], start=1):
            if not metadata or not isinstance(metadata.get("doc_id"), str):
                raise DenseRetrievalError("A title vector is missing its doc_id metadata.")
            title_ranks.setdefault(metadata["doc_id"], rank)

        # Chroma sorts by nearest distance. Keep each article's first (best) passage hit.
        content_ranks: dict[str, int] = {}
        best_passages: dict[str, int] = {}
        for metadata in content_hits["metadatas"][0]:
            if not metadata or not isinstance(metadata.get("doc_id"), str):
                raise DenseRetrievalError("A content vector is missing its doc_id metadata.")
            doc_id = metadata["doc_id"]
            if doc_id in content_ranks:
                continue
            passage_index = metadata.get("passage_index")
            if not isinstance(passage_index, int):
                raise DenseRetrievalError(f"Content vector for {doc_id!r} has no passage_index.")
            content_ranks[doc_id] = len(content_ranks) + 1
            best_passages[doc_id] = passage_index

        candidate_ids = set(title_ranks) | set(content_ranks)
        rrf_scores: dict[str, float] = {}
        for doc_id in candidate_ids:
            score = 0.0
            if doc_id in title_ranks:
                score += self.title_weight / (self.rrf_k + title_ranks[doc_id])
            if doc_id in content_ranks:
                score += self.content_weight / (self.rrf_k + content_ranks[doc_id])
            rrf_scores[doc_id] = score

        sorted_ids = sorted(candidate_ids, key=lambda doc_id: (-rrf_scores[doc_id], doc_id))[:top_k]
        results: list[DenseSearchResult] = []
        for rank, doc_id in enumerate(sorted_ids, start=1):
            article = self.articles.get(doc_id)
            if article is None:
                raise DenseRetrievalError(f"Index returned doc_id {doc_id!r}, which is absent from JSONL.")
            passage_index = best_passages.get(doc_id)
            passage_text = None
            if passage_index is not None:
                passages = self._content_passages(doc_id)
                if passage_index >= len(passages):
                    raise DenseRetrievalError(
                        f"Stored passage index {passage_index} for {doc_id!r} does not match the "
                        "current JSONL/chunking settings. Rebuild the dense index."
                    )
                passage_text = passages[passage_index]
            results.append(
                DenseSearchResult(
                    doc_id=doc_id,
                    rank=rank,
                    score=rrf_scores[doc_id],
                    article=article,
                    title_rank=title_ranks.get(doc_id),
                    content_rank=content_ranks.get(doc_id),
                    passage_index=passage_index,
                    passage_text=passage_text,
                )
            )
        return results
