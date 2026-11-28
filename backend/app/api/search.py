from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.services.retrieval_service import search_papers


router = APIRouter(prefix="/search", tags=["Search"])

DbSession = Annotated[Session, Depends(get_db)]


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    paper_id: int | None = Field(default=None, gt=0)


@router.post("/")
def semantic_search(request: SearchRequest, db: DbSession):
    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty",
        )

    results = search_papers(
        query=query,
        db=db,
        top_k=request.top_k,
        paper_id=request.paper_id,
    )

    return {
        "query": query,
        "total_results": len(results),
        "results": results,
    }