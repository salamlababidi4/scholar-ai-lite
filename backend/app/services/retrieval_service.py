from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.paper import Paper
from backend.app.models.paper_chunk import PaperChunk
from backend.app.services.embedding_service import generate_embedding


def search_papers(
    query: str,
    db: Session,
    top_k: int = 5,
    paper_id: int | None = None,
):
    query_embedding = generate_embedding(query)

    distance = PaperChunk.embedding.cosine_distance(
        query_embedding
    )

    statement = (
        select(
            PaperChunk,
            Paper.title,
            distance.label("distance"),
        )
        .join(Paper, Paper.id == PaperChunk.paper_id)
        .where(PaperChunk.embedding.is_not(None))
    )

    if paper_id is not None:
        statement = statement.where(
            PaperChunk.paper_id == paper_id
        )

    statement = statement.order_by(distance).limit(top_k)

    results = db.execute(statement).all()

    return [
        {
            "paper_id": chunk.paper_id,
            "title": title,
            "chunk_index": chunk.chunk_index,
            "page_number": chunk.page_number,
            "text": chunk.text,
            "similarity": round(1 - float(score), 4),
        }
        for chunk, title, score in results
    ]