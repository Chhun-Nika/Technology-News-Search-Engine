# Notebooks

The numbered notebooks follow the project workflow:

1. `01_dataset_profiling.ipynb` explores the source dataset.
2. `02_data_preprocessing.ipynb` prepares the normalized JSONL corpus.
3. `03_inverted_index.ipynb` builds and inspects the lexical index.
4. `04_boolean_retrieval.ipynb` demonstrates Boolean retrieval.
5. `05_tfidf_retrieval.ipynb` explores TF-IDF ranking.
6. `06_bm25_retrieval.ipynb` explores BM25 ranking.
7. `07_dense_retrieval.ipynb` runs dense top-k search and displays clickable article links.
8. `08_hybrid_retrieval.ipynb` demonstrates hybrid fusion of BM25 and dense rankings.
9. `09_relevance_judging.ipynb` presents pooled articles with full text and saves 0–2 relevance grades.
10. `10_retrieval_evaluation.ipynb` compares retrieval runs using shared queries, qrels, and metrics.

The notebooks call shared implementations in `scripts/` and `backend/app/`; stable reusable logic belongs there rather than duplicated in notebooks.
