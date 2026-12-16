# Corpus handling

`loader.py` provides the shared raw Parquet loader and normalized-record validation used by application code and `notebooks/02_data_preprocessing.ipynb`. It preserves source title/content, generates stable IDs from the corpus contract, and returns row-level issues. It does not clean text or remove duplicates.

See [the corpus contract](../../../docs/corpus-contract.md) for the schema and ID rules.
