from typing import Annotated

import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.services.rag_service import ask_question


router = APIRouter(prefix="/chat", tags=["Chat"])

DbSession = Annotated[Session, Depends(get_db)]


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    paper_id: int | None = Field(default=None, gt=0)
    top_k: int = Field(default=5, ge=1, le=5)


@router.post("/")
def chat(request: ChatRequest, db: DbSession):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty",
        )

    try:
        return ask_question(
            question=question,
            db=db,
            paper_id=request.paper_id,
            top_k=request.top_k,
        )

    except requests.RequestException:
        raise HTTPException(
            status_code=503,
            detail="Local AI model is unavailable or timed out",
        )