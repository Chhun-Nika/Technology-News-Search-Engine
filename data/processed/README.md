# Processed data

Stores normalized corpus records ready for indexing and application use. Regenerate `techcrunch_articles.jsonl` and its diagnostics report by running `python scripts/prepare_corpus.py` from the repository root after installing the spaCy English model. Each JSONL record preserves its original fields and adds lemmatized `title_tokens` and `content_tokens`. The command, schema behavior, and failure handling are documented in [`scripts/README.md`](../../scripts/README.md).

Generated corpus and report files are excluded from Git. Do not commit article text or derived files containing article content.
