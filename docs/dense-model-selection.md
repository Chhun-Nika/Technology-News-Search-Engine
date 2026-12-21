# Dense Retrieval Model Selection

## Recommendation

Use **`BAAI/bge-small-en-v1.5` as the first candidate** for dense retrieval. Treat this as a provisional choice until it is evaluated with project queries and human relevance judgments.

The model card identifies it as an English retrieval embedding model with a 384-dimensional vector, a 512-token sequence length, 33.4 million parameters, and an MIT license. It supports local use through Sentence Transformers and Transformers. See the [model card](https://huggingface.co/BAAI/bge-small-en-v1.5).

It is a practical fit for this project because the 10,265-article corpus is modest, the model is small enough to run locally, and 384-dimensional vectors keep the index compact. The model card's reported benchmark scores are useful context, but do not establish that it will perform best on this TechCrunch corpus.

## Shortlist

| Model | Role in selection | Notes |
|---|---|---|
| [`BAAI/bge-small-en-v1.5`](https://huggingface.co/BAAI/bge-small-en-v1.5) | Primary candidate | English; 384 dimensions; 512-token input; 33.4M parameters; MIT. |
| [`intfloat/e5-small-v2`](https://huggingface.co/intfloat/e5-small-v2) | Comparison candidate | English; 384 dimensions; 512-token input; MIT. Its usage format distinguishes queries from passages, so follow its model-card prefixes consistently. |
| [`sentence-transformers/all-MiniLM-L6-v2`](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | Lightweight baseline | Smaller and fast, but its shorter input limit makes it less suitable for directly embedding long article text. |

PyTorch's current macOS guidance supports Python 3.10–3.14, so the selected Python 3.14 environment can run the local inference path. Check the [PyTorch installation guidance](https://pytorch.org/get-started/locally/) when adding model dependencies.

## Document representation

Do not embed an entire article as a single unbounded string. BGE small has a 512-token input limit, while the selected corpus contains longer articles. Embed each article title separately, split article content into bounded passages, and retain `doc_id` plus a passage identifier for each content vector. Search title and content vectors independently, then combine their article rankings with configurable field weights. At query time, map passages back to their articles and collapse multiple passages from one article into one article result.

The initial chunk size, overlap, field separation, and score-fusion approach are recorded in the [dense index contract](dense-index-contract.md). Validate and tune them during issue #45 using project queries and relevance judgments. Keep the original readable article text available for display and later RAG context; embeddings are an additional index representation.

## How to confirm the choice

1. Use the same prepared corpus, query set, and relevance judgments for each candidate.
2. Generate passage embeddings in batches and record model revision, chunk settings, and index settings.
3. Compare dense retrieval with Precision@K, pooled Recall@K, and nDCG@K using the project's evaluation workflow.
4. Record embedding time, index size, and query latency on the team's available machine.
5. Select the model based on retrieval quality and practical runtime. Test hybrid fusion with the chosen dense model and the sparse baseline afterward.

The project query set and relevance judgments are not complete yet, so this recommendation is a starting point rather than a measured winner.
