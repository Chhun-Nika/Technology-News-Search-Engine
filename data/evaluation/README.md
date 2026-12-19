# Evaluation data

This directory holds the planned offline retrieval evaluation inputs. The JSON files are intentionally empty templates until the team agrees on queries and begins judging.

- `queries.json` — query IDs, query text, and topic category.
- `candidate-pool.json` — deduplicated per-query candidates and each retrieval run's original rank. Populate after running the selected systems.
- `qrels.json` — human relevance grades for query-document pairs.
- `judging-protocol.md` — pooling workflow, relevance scale, and interpretation limits.

The processed article JSONL remains the canonical source for article text and metadata. Refer to articles by `doc_id`; do not copy the full corpus into these evaluation files. Keep the candidate-to-run/rank mapping hidden from judges until relevance judgments are complete.
