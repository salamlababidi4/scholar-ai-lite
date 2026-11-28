from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.paper import Paper
from backend.app.schemas.paper import PaperCreate, PaperResponse

from pathlib import Path
from uuid import uuid4

import pymupdf
from fastapi import File, UploadFile

from backend.app.services.pdf_service import extract_pdf_text

from backend.app.services.ingestion_service import ingest_paper
from backend.app.services.indexing_service import index_paper_embeddings

from backend.app.services.metadata_service import extract_metadata

router = APIRouter(prefix="/papers", tags=["Papers"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/",
    response_model=PaperResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_paper(paper: PaperCreate, db: DbSession):
    new_paper = Paper(**paper.model_dump())

    db.add(new_paper)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A paper with this DOI already exists",
        )

    db.refresh(new_paper)
    return new_paper


@router.get("/", response_model=list[PaperResponse])
def list_papers(db: DbSession):
    return db.scalars(
        select(Paper).order_by(Paper.id.desc()).limit(100)
    ).all()

MAX_PDF_SIZE = 20 * 1024 * 1024  # 20 MB
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "data" / "uploads"


@router.post("/upload", status_code=status.HTTP_201_CREATED)
def upload_paper(file: UploadFile = File(...)):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed",
        )

    # Read at most 20 MB + 1 byte to detect oversized files.
    content = file.file.read(MAX_PDF_SIZE + 1)

    if len(content) > MAX_PDF_SIZE:
        raise HTTPException(
            status_code=413,
            detail="PDF exceeds the 20 MB limit",
        )

    # Check PDF file signature.
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file",
        )

    # Verify that PyMuPDF can actually open the PDF.
    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            if document.page_count == 0 or document.needs_pass:
                raise ValueError("Empty or password-protected PDF")
    except (pymupdf.FileDataError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot process PDF: {exc}",
        )

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid4().hex}.pdf"
    stored_path = UPLOAD_DIR / stored_filename

    stored_path.write_bytes(content)

    try:
        extracted = extract_pdf_text(stored_path)
        metadata = extract_metadata(stored_path)

    except Exception as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=422,
            detail=f"PDF processing failed: {exc}",
        )

    return {
        "filename": file.filename,
        "stored_filename": stored_filename,
        "page_count": extracted["page_count"],
        "pages": extracted["pages"],
        "metadata": metadata,
    }


@router.post("/{paper_id}/attach-pdf")
def attach_pdf_to_paper(
    paper_id: int,
    db: DbSession,
    stored_filename: str,
):
    paper = db.get(Paper, paper_id)

    if paper is None:
        raise HTTPException(
            status_code=404,
            detail="Paper not found",
        )

    # Accept only UUID-generated PDF filenames.
    from uuid import UUID

    try:
        UUID(stored_filename.removesuffix(".pdf"))
        if not stored_filename.endswith(".pdf"):
            raise ValueError()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid stored filename",
        )

    pdf_path = UPLOAD_DIR / stored_filename

    if not pdf_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded PDF not found",
        )

    paper.pdf_path = str(pdf_path)
    db.commit()
    db.refresh(paper)

    return {
        "message": "PDF attached successfully",
        "paper_id": paper.id,
        "pdf_path": paper.pdf_path,
    }

@router.get("/{paper_id}", response_model=PaperResponse)
def get_paper(paper_id: int, db: DbSession):
    paper = db.get(Paper, paper_id)

    if paper is None:
        raise HTTPException(
            status_code=404,
            detail="Paper not found",
        )

    return paper

@router.post("/{paper_id}/process")
def process_paper(paper_id: int, db: DbSession):
    paper = db.get(Paper, paper_id)

    if paper is None:
        raise HTTPException(
            status_code=404,
            detail="Paper not found",
        )

    try:
        ingestion = ingest_paper(paper_id, db)
        indexing = index_paper_embeddings(paper_id, db)

        return {
            "paper_id": paper_id,
            "page_count": ingestion["page_count"],
            "chunk_count": ingestion["chunk_count"],
            "indexed_chunks": indexing["indexed_chunks"],
            "status": "ready",
        }

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Paper processing failed",
        )