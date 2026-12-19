# Evaluation code

Contains reusable ranking metrics for offline retrieval experiments. `metrics.py` provides Precision@k, pooled Recall@k, MRR@k, nDCG@k, and macro-average run evaluation. Pooled recall is relative to judged qrels and must not be described as corpus-wide recall unless relevance judgments cover the full corpus.
