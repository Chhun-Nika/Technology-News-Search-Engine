# Indexing

Builds and persists the data structures used to search the processed corpus. `dense_index.py` creates separate Chroma collections for article titles and sentence-aware content passages using BGE-small embeddings; `chunking.py` contains the reusable passage splitter. Rebuild indexes from the prepared JSONL with `python scripts/build_dense_index.py` from the repository root.
