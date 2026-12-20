# Services

`api.ts` isolates `searchAPI`, `ragAPI`, `relatedAPI`, and `fromDoc`. Mock mode is on by default and uses `mockData.ts`. Set `VITE_USE_MOCK_DATA=false` and configure `VITE_API_BASE_URL` to route search and RAG requests to the backend. `ragAPI` exposes sentence objects shaped as `{ text, cite }` to the UI and normalizes the backend response in this module.

The search and RAG response shapes in `frontend/README.md` are expected adapter contracts; update them to match the finalized backend schemas before connecting live endpoints.
