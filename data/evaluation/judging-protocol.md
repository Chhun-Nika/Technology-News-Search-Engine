# Relevance Judging Protocol

This protocol defines the planned human-judgment process. It does not contain completed queries, pooled search results, or judgments.

## Planned evaluation setup

- Use one shared set of 12 information-need queries, aiming for two queries in each of six topic areas: AI and machine learning; software and cloud computing; cybersecurity and privacy; startups and innovation; fintech and the digital economy; emerging technology.
- For every query, pool the top 10 results from each retrieval run selected for comparison (initially TF-IDF, BM25, and dense when available).
- Deduplicate the judging pool by stable `doc_id` within each query, while retaining each run's original rank in `candidate-pool.json`.
- Present candidates in randomized order without system names or ranks. Judges assess article relevance to the query, not which system returned it.
- Store one relevance grade per query-document pair in `qrels.json`.

The planned pool size is at most 360 unique query-document pairs for 12 queries and three retrieval runs (12 x 10 x 3), before overlap-based deduplication. This is a workload estimate, not a required number of judgments.

## Relevance scale

- `0` — Not relevant: the article does not meaningfully address the information need.
- `1` — Partially relevant: the article addresses part of the information need or is meaningfully related but incomplete.
- `2` — Highly relevant: the article directly and substantially addresses the information need.

Judge from the title and article text. Read further into the article when the title or search snippet is not enough to decide. Do not use the system rank as evidence of relevance.

## Consistency

Both team members should independently judge the same small pilot batch, compare disagreements, and agree on how to apply the scale. They can then divide the remaining candidates. Record unresolved disagreements and any changes to this rubric.

## Interpretation and limits

Pooling avoids judging the entire corpus, but the pool is incomplete: an article that no included run retrieved will not be judged. Metrics such as Precision@10 and nDCG@10 can be computed for runs whose top 10 results are covered by the pool. Recall based on these qrels is pooled recall, not guaranteed corpus-wide recall. If another run (such as hybrid) is added later, add its top results to the pool, judge new candidates, and recalculate all runs against the expanded qrels.
