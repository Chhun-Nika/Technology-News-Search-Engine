# Project scripts

Contains repeatable command-line workflows, such as preparing the corpus and building indexes. Scripts should call shared project code rather than duplicate its logic.

## Prepare the corpus

From the repository root, run:

```powershell
python scripts/prepare_corpus.py
```

The command reads `data/raw/techcrunch_articles.parquet` and writes normalized JSON Lines records to `data/processed/techcrunch_articles.jsonl`. Each record preserves the original article fields and includes `title_tokens` and `content_tokens` produced by the project's spaCy lemmatization and stop-word rules. Original title and content remain unchanged for display and RAG use. It also writes `data/processed/techcrunch_articles.report.json` with row-level validation issues, exact-duplicate removals, and duplicate review flags. Both generated files are ignored by Git because they contain article data or corpus-derived diagnostics.

Override paths when needed:

```powershell
python scripts/prepare_corpus.py --input path/to/source.parquet --output path/to/articles.jsonl --report path/to/report.json
```

The source must be a readable Parquet file with `title` and `content` columns. Install project dependencies and download the spaCy model once with `python -m spacy download en_core_web_sm` before running the command. Required-field errors exclude those rows and are listed in the report; optional missing or invalid values are normalized to `null`. Only complete normalized-record repeats are removed; matching URLs, content hashes, exact content, or normalized titles are retained and reported for review. The command returns exit code `0` when both outputs are written, including when row-level validation errors were recorded. A missing, unreadable, or incompatible input, unavailable spaCy model, invalid path configuration, or output-write failure returns exit code `1`. Each output is written through a temporary file so incomplete JSON does not replace an existing file.
