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
