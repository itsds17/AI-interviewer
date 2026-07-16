from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn

from app.api import auth, interview, resume, report
from app.core.config import settings
from app.core.database import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Interviewer API",
    description="Agentic AI interview system powered by LangChain + LangGraph + RAG",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import os
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(resume.router, prefix="/api/resume", tags=["Resume"])
app.include_router(interview.router, prefix="/api/interview", tags=["Interview"])
app.include_router(report.router, prefix="/api/report", tags=["Report"])


@app.on_event("startup")
async def startup_event():
    """Seed ChromaDB question bank on startup."""
    try:
        from app.services.rag_service import seed_question_bank
        count = seed_question_bank()
        print(f"ChromaDB question bank ready: {count} questions indexed")
    except Exception as e:
        print(f"ChromaDB seeding failed (non-critical): {e}")


@app.get("/")
def root():
    return {
        "message": "AI Interviewer API",
        "version": "2.0.0",
        "stack": ["LangChain", "LangGraph", "GPT-4o", "Whisper", "ChromaDB RAG", "Fine-tuning ready"]
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/rag/stats")
def rag_stats():
    """Check RAG question bank status."""
    try:
        from app.services.rag_service import get_bank_stats
        return get_bank_stats()
    except Exception as e:
        return {"error": str(e), "seeded": False}


@app.get("/api/finetuning/status")
def finetuning_status():
    """Check if fine-tuned evaluator model is configured."""
    import os
    model = os.getenv("FINE_TUNED_EVALUATOR_MODEL")
    return {
        "fine_tuned_model_configured": bool(model),
        "model_id": model or "Not configured — using gpt-4o with full rubric prompts",
        "how_to_train": "Run: python -m app.finetuning.finetune_evaluator train",
    }


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
