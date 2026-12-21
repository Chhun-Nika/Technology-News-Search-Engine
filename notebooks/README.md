# Notebooks

Contains exploratory notebooks for dataset inspection, preprocessing experiments, retrieval comparisons, and evaluation analysis. Move stable reusable logic into the backend or scripts.

- `03_dense_retrieval.ipynb` runs top-k dense searches against the local Chroma index and displays article metadata and clickable source links.
- `07_hybrid_retrieval.ipynb` combines BM25 and dense rankings with RRF `k=60` and exposes the per-method ranks and fusion contributions.
- `04_retrieval_evaluation.ipynb` loads evaluation queries, qrels, and ranked runs, then compares systems with shared reusable metrics. It is a scaffold until judgments and runs are available.
Contains notebooks for dataset inspection, preprocessing, indexing, retrieval comparisons, and evaluation analysis. `02_data_preprocessing.ipynb` saves the processed JSONL corpus and diagnostics report. `03_inverted_index.ipynb` builds the persisted title and content indexes and reloads them for inspection. `04_boolean_retrieval.ipynb` demonstrates Boolean queries and query validation. `05_tfidf_retrieval.ipynb` inspects TF-IDF weights, ranks articles with cosine similarity, and displays common-format results. `06_bm25_retrieval.ipynb` demonstrates configurable BM25 scoring and ranked results. The notebooks call shared implementations in `scripts/` and `backend/app/`; stable reusable logic belongs there rather than duplicated in notebooks.
