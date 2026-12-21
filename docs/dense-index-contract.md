# Dense Retrieval Data and Index Contract

## Purpose

This document defines how dense retrieval reads the prepared corpus and what it stores in Chroma. The processed JSONL remains the canonical article store shared by lexical retrieval, dense retrieval, the frontend, and RAG.

## Canonical input

Read `data/processed/techcrunch_articles.jsonl`. Each line is one normalized article. The corpus contract requires a stable `doc_id`, `title`, and original `content`, with optional `published_at`, `url`, and other source fields. The prepared records also contain `title_tokens` and `content_tokens` for lexical retrieval.

For dense retrieval, embed the original readable `title` and `content` as separate fields, not the lemmatized token arrays. Keep the text as supplied by the prepared corpus; do not rewrite it during indexing. Store one title vector per article and multiple bounded content passage vectors when needed. This lets retrieval control the title's contribution independently from article body matches.

## Initial passage chunking policy

- Split article `content` on sentence boundaries and pack adjacent sentences into passages.
- Target **400 BGE tokenizer tokens of article text per passage** and carry approximately **50 tokens of overlap** between consecutive passages, keeping sentence boundaries where possible.
- Do not prepend the title to content passages; title and content have separate vectors and scores.
- Count content passage tokens with the loaded BGE tokenizer, including model-added special tokens. Keep each final encoded input at or below **512 tokens**; do not rely on silent model truncation.
- If a single sentence exceeds the available passage budget, split that sentence into tokenizer-based windows with the same approximate overlap.
- Preserve original `title` and `content` in JSONL. Chunk text is a runtime representation for embedding and RAG context, not a replacement for the article record.

The 400/50 settings are initial engineering choices, not measured optimal values. Record them with the index build and revisit them during retrieval evaluation.

## Chroma record

Use two Chroma collections in the same persistent database: one for article titles and one for article content passages.

The initial collection names are `article_titles` and `article_content_passages`. Use cosine distance and unit-normalized vectors for both collections.

| Chroma field | Value | Reason |
|---|---|---|
| Title collection ID | Deterministic ID derived from `doc_id` | One title vector per article. |
| Title collection embedding | BGE-small embedding of the original title text | Scores headline relevance independently. |
| Content collection ID | Deterministic ID derived from `doc_id` and passage number | One vector per content passage. |
| Content collection embedding | BGE-small embedding of that content passage only | Retrieves relevant body sections without title influence. |
| Metadata | `doc_id`; `passage_index` for content records | Maps hits back to the canonical article and passage. |
| Document text | Omitted | Avoids duplicating article or passage text in Chroma. |

Do not use Chroma's automatically generated embeddings. The indexing code must explicitly create vectors with the selected BGE model and add those embeddings to the collection.

## Embedding runtime

Use `BAAI/bge-small-en-v1.5` through Sentence Transformers (`sentence-transformers==6.3.0`) with PyTorch (`torch==2.16.0`). Load it with `SentenceTransformer("BAAI/bge-small-en-v1.5")`. Encode titles and content passages as unprompted documents, and encode each user query once using BGE's documented query instruction. Search both Chroma collections with the query vector. A local Python 3.14 environment successfully loaded the model and returned a 384-dimensional embedding. Chroma may install `onnxruntime` as a package dependency, but the project does not use it to generate BGE embeddings.

## Lookup and result flow

1. At backend startup, read the JSONL into a `doc_id`-to-article lookup, validating that IDs are present and unique.
2. Build content-only passages using the documented chunking settings. Keep an in-memory `(doc_id, passage_index)` mapping to passage text for dense hits and RAG context.
3. Encode each query once with BGE's query instruction (`Represent this sentence for searching relevant passages: `) and search the title and content collections independently. Chroma returns IDs, distances, and metadata for both fields.
4. Collapse multiple content passage hits to one article-level content rank, then combine title and content rankings with weighted reciprocal rank fusion: `title_weight / (k + title_rank) + content_weight / (k + content_rank)`. The initial weights are `2.0` for title and `1.0` for content, with `k=60`; tune the field weights and candidate depths using evaluation queries and relevance judgments.
5. Resolve each candidate `doc_id` through the JSONL lookup. Use the full article record for display results (title, source, date, URL, content/snippet) and the relevant passage text plus source metadata for RAG.

The frontend receives results from the backend API; it does not read JSONL or access Chroma directly.

## Persistence and reproducibility

Persist the Chroma collection under `data/indexes/` as a generated, ignored artifact. Record the embedding model and revision, embedding dimension, distance metric, chunk size and overlap, preprocessing/version, and corpus source or build fingerprint in index configuration/metadata. Rebuild the index from the processed JSONL when these inputs change. Do not commit the generated collection or article text.

## Decisions still required before full indexing

- Content passage candidate depth and how multiple passage hits determine the article-level content rank.
- Title/content reciprocal-rank-fusion weights and candidate depths, to be tuned through evaluation.
- Final model revision to record with the index build.

These choices should be settled in the dense retrieval implementation before creating a full persistent index.
