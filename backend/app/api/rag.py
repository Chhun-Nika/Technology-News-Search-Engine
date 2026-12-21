"""Question answering endpoint backed by the existing RAG pipeline."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from backend.app.api.schemas import RagAskRequest, RagResponse
from backend.app.rag.generator import GenerationError
from backend.app.rag.pipeline import RagPipeline

router = APIRouter(tags=["rag"])


@router.post("/rag", response_model=RagResponse)
async def ask_rag(payload: RagAskRequest, request: Request) -> RagResponse:
    """Return an answer generated from hybrid-retrieved article evidence."""
    pipeline: RagPipeline | None = getattr(request.app.state, "rag_pipeline", None)
    if pipeline is None:
        raise HTTPException(
            status_code=503,
            detail="RAG is unavailable. Check that GEMINI_API_KEY is configured in the backend environment.",
        )

    try:
        response = pipeline.answer(payload.question, top_k=payload.top_k)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GenerationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (OSError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail="RAG is temporarily unavailable.") from exc

    return RagResponse(
        query=response.query,
        answer=response.answer,
        sources=[source.to_dict() for source in response.sources],
        model=response.model,
    )
