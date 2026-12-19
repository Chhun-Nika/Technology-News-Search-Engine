# Retrieval

Implements query processing and search methods over the available indexes, then returns ranked article results. `dense.py` searches the separate Chroma title and content-passage collections with BGE and combines their article ranks using weighted reciprocal rank fusion. It resolves result IDs against the processed JSONL so callers receive canonical article data and the best matching passage.
