"""FastAPI application entry point for the technology news search backend."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.schemas import HealthResponse
from backend.app.api.rag import router as rag_router
from backend.app.api.search import router as search_router
from backend.app.rag.generator import GenerationError, GeminiGenerator
from backend.app.rag.pipeline import RagPipeline, RagSettings
from backend.app.retrieval.dense import DenseRetriever
from backend.app.retrieval.bm25 import BM25Retriever
from backend.app.retrieval.hybrid import HybridRetriever
from backend.app.retrieval.tfidf import TfidfRetriever


def create_app() -> FastAPI:
    """Create the API application with frontend CORS settings."""
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        bm25_retriever = BM25Retriever()
        tfidf_retriever: TfidfRetriever | None = None
        dense_retriever: DenseRetriever | None = None
        try:
            tfidf_retriever = TfidfRetriever()
            dense_retriever = DenseRetriever()
            hybrid_retriever = HybridRetriever(
                bm25_retriever=bm25_retriever,
                dense_retriever=dense_retriever,
            )
        except Exception:
            if tfidf_retriever is not None:
                tfidf_retriever.close()
            bm25_retriever.close()
            raise
        rag_generator: GeminiGenerator | None = None
        rag_pipeline: RagPipeline | None = None
        try:
            rag_generator = GeminiGenerator.from_env()
            rag_pipeline = RagPipeline(
                hybrid_retriever,
                rag_generator,
                settings=RagSettings.from_env(),
                model_name=rag_generator.model,
            )
        except GenerationError:
            # Keep search available when the Gemini key or SDK is not configured.
            rag_pipeline = None
        application.state.bm25_retriever = bm25_retriever
        application.state.tfidf_retriever = tfidf_retriever
        application.state.dense_retriever = dense_retriever
        application.state.hybrid_retriever = hybrid_retriever
        application.state.rag_pipeline = rag_pipeline
        try:
            yield
        finally:
            if rag_generator is not None:
                rag_generator.close()
            hybrid_retriever.close()
            if tfidf_retriever is not None:
                tfidf_retriever.close()
            bm25_retriever.close()

    app = FastAPI(
        title="Technology News Search API",
        version="0.1.0",
        description="Search technology news with lexical, dense, and hybrid retrieval, and ask grounded questions.",
        lifespan=lifespan,
    )
    configured_origins = os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    allowed_origins = [origin.strip() for origin in configured_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    app.include_router(search_router)
    app.include_router(rag_router)

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    def health() -> HealthResponse:
        """Report that the API process is running."""
        return HealthResponse(status="ok")

    return app


app = create_app()
