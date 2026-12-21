# Retrieval

Implements query processing and search over the persisted corpus indexes.

## Boolean retrieval

boolean_retrieval.py evaluates Boolean expressions over separate title and content indexes. A term matches an article if it occurs in either field. AND, OR, and NOT operate on document-ID sets; NOT means every indexed document except those matching its operand. Results are unranked and include matching IDs and normalized article records with original text and metadata. Retrieval token arrays are omitted from returned article records.

Query operators are case-insensitive. Precedence is NOT, then AND, then OR. Parentheses group expressions. Operators must be explicit, so AI startup is malformed; use AI AND startup. A quoted multiword operand requires each processed term to occur in the same article, but is not exact phrase matching because token positions are not indexed.

Run notebooks/04_boolean_retrieval.ipynb for an interactive walkthrough. BooleanRetriever.search(query) returns the common response format with score=None.

## TF-IDF retrieval

The shared TF-IDF helpers in tfidf.py use the classic convention tf(t,d) = raw occurrence count and idf(t) = ln(N / df(t)). Here df counts documents containing a term in either title or content. Query and document weights are tf(t,d) * idf(t). Query text uses the shared spaCy pipeline. Out-of-vocabulary terms are ignored, and a term present in every document has IDF zero.

Title and content vectors remain separate and use the shared IDF. TfidfRetriever computes a cosine score per field and combines them with a normalized 2:1 title-to-content ratio (TITLE_SCORE_WEIGHT = 2, CONTENT_SCORE_WEIGHT = 1). This gives title matches more influence while allowing content-only matches. Tune the ratio through evaluation.

All methods return RetrievalResponse, containing SearchResult items with doc_id, article, and score. TF-IDF results are sorted by descending cosine score and capped at top_k (default 10); Boolean results are unranked with score=None.

Run notebooks/05_tfidf_retrieval.ipynb to inspect weights and ranked results. TfidfRetriever.search(query, top_k=10) returns the common result format; set top_k=None to return all matches.

## BM25 retrieval

BM25Retriever uses the Okapi BM25 term contribution with `k1=1.5` and `b=0.75` by default. It uses field-specific document frequency and document length/average length for title and content. Query terms are normalized with the shared spaCy pipeline and repeated normalized terms are counted once. Title and content BM25 scores are combined with configurable field weights (default 2:1), then returned in the common result format with per-field score components. Configure `k1`, `b`, `title_score_weight`, and `content_score_weight` in the constructor for evaluation.

Run notebooks/06_bm25_retrieval.ipynb for a parameter and score walkthrough.

## Hybrid retrieval decision

`HybridRetriever` combines BM25 and dense ranked lists with reciprocal rank fusion. Both the hybrid fusion and the dense title/content fusion use `k=60` by default. It retrieves up to 100 candidates from each method, applies equal 1:1 BM25-to-dense weights, and configures the dense title/content stage with 2:1 weights by default. It returns the requested top-k results in the shared `RetrievalResponse` format. Candidate depth and fusion weights are configurable. Keep TF-IDF available as a comparison baseline; the BM25 choice is a project direction, not a claim that it has already outperformed TF-IDF on relevance judgments. Evaluate fusion settings before treating them as optimal.

```python
from backend.app.retrieval import HybridRetriever

with HybridRetriever() as retriever:
    response = retriever.search("AI startup funding", top_k=10)
    for result in response.results:
        print(result.doc_id, result.score, result.score_components, result.article["title"])
```

Each result's `score_components` contains BM25 and dense ranks, their original scores, and each method's RRF contribution. A rank of `0` means that the article was not present in that method's candidate list.
