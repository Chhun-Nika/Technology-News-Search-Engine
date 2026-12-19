# Notebooks

Contains exploratory notebooks for dataset inspection, preprocessing experiments, retrieval comparisons, and evaluation analysis. Move stable reusable logic into the backend or scripts.

- `03_dense_retrieval.ipynb` runs top-k dense searches against the local Chroma index and displays article metadata and clickable source links.
- `04_retrieval_evaluation.ipynb` loads evaluation queries, qrels, and ranked runs, then compares systems with shared reusable metrics. It is a scaffold until judgments and runs are available.
