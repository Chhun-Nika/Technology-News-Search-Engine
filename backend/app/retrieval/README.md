# Boolean Retrieval

`boolean_retrieval.py` evaluates Boolean expressions over the separate title and content indexes created from the processed corpus. A term matches an article if it appears in either field. AND, OR, and NOT operate on document-ID sets; NOT means all indexed documents except those matching its operand. Results are unranked and include matching IDs and normalized article records with original text and metadata; retrieval-only token arrays are omitted from returned article objects.

## Query syntax

- Supported operators: `AND`, `OR`, and unary `NOT` (case-insensitive).
- Precedence: `NOT` first, then `AND`, then `OR`.
- Parentheses can group expressions, for example `(AI OR robotics) AND security`.
- Operators must be explicit; `AI startup` is malformed. Use `AI AND startup`.
- A quoted multiword operand, such as `"machine learning"`, requires every processed term to occur in the same article. It is not exact phrase matching because the index does not store term positions.
- Each operand is normalized with the shared spaCy query pipeline. Its normalized terms must all occur in the article, with each term allowed to match either title or content.

## Use

Run `notebooks/04_boolean_retrieval.ipynb` for an interactive walkthrough. The prepared corpus and index must already exist. Query-time code can use:

```python
from backend.app.retrieval.boolean_retrieval import BooleanRetriever

with BooleanRetriever() as retriever:
    response = retriever.search("AI AND NOT robotics")
    print(response.doc_ids)
    print(response.articles[0] if response.articles else "No matches")
```

The retriever loads the processed corpus records once and discards the derived token arrays from its in-memory article lookup. Empty or malformed queries raise `BooleanQueryError`. If the corpus and index have different document IDs, retrieval raises `BooleanRetrievalError` and asks for the index to be rebuilt.
