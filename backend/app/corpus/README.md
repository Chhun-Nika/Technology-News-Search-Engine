# Corpus handling

`loader.py` provides the shared raw Parquet loader and normalized-record validation used by application code and `notebooks/02_data_preprocessing.ipynb`. It preserves source title/content, generates stable IDs from the corpus contract, and returns row-level issues.

`text_processing.py` provides shared English text normalization, spaCy lemmatization, and tokenization for both articles and queries. It returns retrieval tokens separately; the original title and article text remain unchanged. It handles markup/noise and punctuation without removing protected technical terms or negations. Stemming is not used.

See [the corpus contract](../../../docs/corpus-contract.md) for the schema and ID rules.

Install the English spaCy model once after installing `requirements.txt`:

```powershell
python -m spacy download en_core_web_sm
```
