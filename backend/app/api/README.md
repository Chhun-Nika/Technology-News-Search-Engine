# API routes and contracts

`schemas.py` defines the shared HTTP request and response models. `main.py` creates the FastAPI application, configures CORS for the local Vite frontend, and exposes `/health` for a basic process check.

Frontend contracts:

- `GET /search?query=...&top_k=10&method=...` returns a `SearchResponse`. The shared schema supports `bm25`, `tfidf`, `dense`, and `hybrid`; all four methods are implemented and share the same ranked article response shape.
- `POST /rag` accepts a `RagAskRequest` and returns a `RagResponse` containing the answer string and trusted article source metadata. It uses hybrid retrieval and the hosted Gemini generator.
- `GET /health` reports that the API process is running. It does not yet verify index or Gemini readiness.

All four search methods and the RAG route are implemented. The RAG route is unavailable when `GEMINI_API_KEY` is not configured; search remains available in that case.
