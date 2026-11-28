from fastapi import FastAPI, HTTPException

from backend.app.core.database import check_database_connection
from backend.app.api.papers import router as papers_router
from backend.app.api.search import router as search_router
from backend.app.api.chat import router as chat_router


app = FastAPI(
    title="Scholar AI Lite",
    description="AI-powered academic research assistant",
    version="0.1.0",
)

app.include_router(papers_router)
app.include_router(search_router)
app.include_router(chat_router)

@app.get("/")
def root():
    return {
        "message": "Welcome to Scholar AI Lite",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "scholar-lite-backend",
    }


@app.get("/health/database")
def database_health():
    try:
        database_name = check_database_connection()

        return {
            "status": "connected",
            "database": database_name,
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )