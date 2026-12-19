# Notebooks

Contains notebooks for dataset inspection, preprocessing, indexing, retrieval comparisons, and evaluation analysis. `02_data_preprocessing.ipynb` saves the processed JSONL corpus and diagnostics report. `03_inverted_index.ipynb` builds the persisted title and content indexes and reloads them for inspection. `04_boolean_retrieval.ipynb` demonstrates Boolean queries and query validation. The notebooks call shared implementations in `scripts/` and `backend/app/`; stable reusable logic belongs there rather than duplicated in notebooks.
