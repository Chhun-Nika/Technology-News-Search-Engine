# Services

`api.ts` isolates `searchAPI`, `ragAPI`, `relatedAPI`, and `fromDoc`. Mock mode is on by default and uses `mockData.ts`. Set `VITE_USE_MOCK_DATA=false` and configure `VITE_API_BASE_URL` to route requests to the backend. `searchAPI` accepts a method (`bm25`, `tfidf`, `dense`, or `hybrid`) and normalizes the common ranked result shape. `ragAPI` returns the backend's answer string and source objects.

The Ask AI page calls `/rag` directly; that endpoint performs retrieval internally and returns source labels such as `S1` with article metadata.
