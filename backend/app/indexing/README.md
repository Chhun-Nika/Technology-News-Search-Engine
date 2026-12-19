# Indexing

# Indexing

`inverted_index.py` builds one SQLite database containing two separate inverted indexes from the processed JSONL corpus: `title_postings` and `content_postings`. Keeping the field indexes separate supports future ranking that gives title matches more weight. Term statistics include document frequency across either field, field-specific document frequencies, and field-specific collection frequencies. Document records store title and content token lengths for ranking methods such as BM25.

Build or rebuild the index from the repository root:

```powershell
python scripts/build_inverted_index.py
```

The default input is `data/processed/techcrunch_articles.jsonl`; the default output is `data/indexes/inverted_index.sqlite3`. Use `--input` and `--output` to override these paths. A successful build replaces the previous index only after the new database is complete. Missing or malformed input, missing index fields, or duplicate `doc_id` values fail the build and leave the previous index in place.

The same workflow is available in `notebooks/03_inverted_index.ipynb`, which inspects the processed input, builds the index, then reloads it and displays sample postings. Run `notebooks/02_data_preprocessing.ipynb` first if the processed JSONL file has not been created.

Open the persisted index for query-time use:

```python
from backend.app.indexing.inverted_index import InvertedIndex

with InvertedIndex() as index:
    stats = index.collection_statistics
    term_stats = index.term_statistics("technology")
    title_postings = index.title_postings("technology")
    content_postings = index.content_postings("technology")
```

Use `title_postings(term)` and `content_postings(term)` to query the separate indexes. Each field's posting contains `doc_id` and `term_frequency`. `document_frequency` counts documents where a term occurs in either field, while `title_document_frequency` and `content_document_frequency` count each field separately. The index stores display metadata but not full article bodies; use the processed corpus to retrieve article content for snippets or RAG. Index files are generated artifacts and should not be committed. Rebuild after schema changes; indexes with an older schema version are rejected rather than silently misread.
