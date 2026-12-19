# Generated indexes

Stores indexes built from processed data. Build the field-aware inverted index with `python scripts/build_inverted_index.py`; it writes `inverted_index.sqlite3` here by default. The database is generated, rebuildable, and ignored by Git. See [`backend/app/indexing/README.md`](../../backend/app/indexing/README.md) for its schema and query-time loading API.
