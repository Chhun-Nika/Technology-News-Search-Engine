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

## Build dense indexes

After preparing `data/processed/techcrunch_articles.jsonl`, build the title and content-passage Chroma collections with:

```bash
python scripts/build_dense_index.py
```

The script loads `BAAI/bge-small-en-v1.5` through Sentence Transformers, creates one vector per article title and sentence-aware vectors for the article body, and persists the Chroma database under `data/indexes/chroma/`. It also writes `data/indexes/chroma/dense-index-manifest.json` with the model, dimensions, metric, and passage settings. The index is rebuilt from the prepared JSONL and is excluded from Git.

Use `--corpus`, `--index-dir`, `--model`, `--batch-size`, `--chunk-tokens`, or `--overlap-tokens` to override defaults. Re-running the script replaces the named title and content collections.

## Search the dense index

After building the Chroma collections, run a query from the repository root:

```bash
python scripts/search_dense.py "AI chips for data centers" --top-k 10
```

The command embeds the query with BGE's retrieval instruction, searches title and content passages independently, combines article ranks with weighted reciprocal rank fusion, and looks up result records in the processed JSONL. The starting title/content fusion weights are `2.0:1.0`; `DenseRetriever` exposes them as parameters for later evaluation and tuning.

## Generate evaluation runs and candidate pool

After the team approves `data/evaluation/queries.json` and both indexes are built, run all four methods (TF-IDF, BM25, dense, and hybrid) for each query and save their top results plus the deduplicated judging pool:

```bash
./.venv/bin/python scripts/build_evaluation_pool.py --top-k 10
```

This writes ranked `doc_id` lists to `data/evaluation/retrieval-runs.json` and per-query pooled candidates with each system's rank to `data/evaluation/candidate-pool.json`. The judging notebook hides rank and system metadata. Review the query list before running; rerunning replaces these generated run and pool files.

## Ask the RAG pipeline

After the processed JSONL, SQLite inverted index, and Chroma index are available, install dependencies, copy `.env.example` to `.env`, and set `GEMINI_API_KEY`. Run:

```bash
python scripts/ask_rag.py "What did technology companies announce about AI chips?"
```

This command performs hybrid retrieval locally and sends the question plus selected article evidence to Gemini. It prints the generated answer and source links. It does not expose the API key to the frontend.
