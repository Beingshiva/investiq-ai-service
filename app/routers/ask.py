"""The /ask endpoint — the main Q&A entry point."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from pathlib import Path

from app.config import settings
from app.services.rag_service import RAGService
from app.services.llm_service import LLMService

router = APIRouter(prefix="/ask", tags=["ask"])


class AskRequest(BaseModel):
    filename: str = Field(..., description="PDF filename in uploads/")
    question: str = Field(..., min_length=3, description="Natural language question")


class Citation(BaseModel):
    page: int
    matched_keyword: str


class AskResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation]
    context_pages_used: int
    model: str


_rag = RAGService()


@router.get("/status")
def llm_status():
    """Check if Ollama is up and which model is loaded."""
    llm = LLMService()
    return {
        "ollama_base_url": llm.base_url,
        "model": llm.model,
        "available": llm.is_available(),
    }


@router.post("", response_model=AskResponse)
def ask(req: AskRequest):
    """
    Ask a natural-language question about a report.
    Returns a grounded answer with page citations.
    """
    uploads_dir = Path(settings.uploads_dir).resolve()
    try:
        result = _rag.answer_question(req.filename, req.question, uploads_dir)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=f"LLM error: {e}")