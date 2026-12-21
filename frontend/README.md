# TechNews frontend

React and TypeScript frontend for technology article search and single-answer RAG. Reusable UI lives under `src/components`, page state and orchestration live under `src/pages`, and backend communication plus mock responses live under `src/services`.

The header uses the logo image at `public/images/logo.png` and displays the name “TechNews” beside it.

## Run locally

From this directory:

```bash
npm install
npm run dev
```

Mock data is enabled by default. To connect to the backend, copy `.env.example` to `.env`, set `VITE_API_BASE_URL`, and set `VITE_USE_MOCK_DATA=false`.

## Frontend API adapter contract

The current search adapter calls the backend search route. Set `VITE_USE_MOCK_DATA=false` to use it; the default mock mode returns the same sample results regardless of selected method.

- `GET /search?query=...&top_k=...&method=...` returns `{ "query": "...", "method": "hybrid", "results": [{ "article": { ...article fields }, "score": 0.0, "rank": 1 }] }`. Supported methods are `bm25`, `tfidf`, `dense`, and `hybrid`.
- `POST /rag` accepts `{ "question": "...", "top_k": 3 }` and returns `{ "query": "...", "answer": "... [S1]", "model": "...", "sources": [{ "citation_id": "S1", "doc_id": "...", "title": "...", "excerpt": "...", "url": "..." }] }`.
- Article detail uses the corpus contract fields such as `doc_id`, `title`, `content`, `published_at`, `url`, and `source`.

Ask AI sends one request to `/rag`; the backend handles hybrid retrieval and generation together. The related-article service uses local mock data for now; a related-articles endpoint is not in the current API contract.
