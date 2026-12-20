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

The service adapter is prepared for these endpoint shapes; align it with the backend schemas before enabling API mode:

- `GET /search?query=...&top_k=...` returns `{ "results": [{ "article": { ...article fields }, "score": 0.0, "rank": 1 }] }`.
- `POST /rag` accepts `{ "question": "...", "top_k": 3 }`. The adapter normalizes either a sentence array or `{ "answer": [{ "text": "...", "cite": "doc_id" }] }` into the sentence array consumed by the UI.
- Article detail uses the corpus contract fields such as `doc_id`, `title`, `content`, `published_at`, `url`, and `source`.

These are adapter expectations, not claims about the backend implementation. The related-article service uses local mock data for now; a related-articles endpoint is not in the current API contract.
