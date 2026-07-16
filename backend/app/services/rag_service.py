"""
RAG Service — Question Bank Retrieval using ChromaDB.

How it fits into the project:
  1. On startup, we embed all questions in question_bank.py into ChromaDB
     using sentence-transformers (runs locally, no API cost)
  2. When generating interview questions, we first RETRIEVE the top-k most
     relevant expert questions from ChromaDB based on candidate skills + JD
  3. These retrieved questions are passed to the LangGraph question generator
     as grounding context — the LLM blends them with custom AI-generated ones

Why ChromaDB (not Pinecone):
  - Runs locally — zero cost, zero API key needed
  - Perfect for a portfolio project
  - Swap to Pinecone in 5 lines for production

RAG Pipeline:
  Skills + JD text
       ↓
  sentence-transformers embed (local, free)
       ↓
  ChromaDB cosine similarity search
       ↓
  Top-5 relevant expert questions retrieved
       ↓
  Injected into LangGraph question generator prompt
       ↓
  GPT-4o blends retrieved + generated questions
"""

import os
import json
from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings
from app.services.question_bank import QUESTION_BANK

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "../../chroma_db")
COLLECTION_NAME = "interview_questions"

_client: Optional[chromadb.PersistentClient] = None
_collection = None


def get_chroma_client():
    """Get or create ChromaDB persistent client."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=CHROMA_PATH,
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def get_collection():
    """Get or create the question bank collection."""
    global _collection
    if _collection is None:
        client = get_chroma_client()
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def seed_question_bank(force: bool = False) -> int:
    """
    Seed ChromaDB with expert questions from question_bank.py.
    Uses sentence-transformers for local embeddings (no OpenAI cost).
    Returns number of questions added.
    """
    collection = get_collection()

    # Skip if already seeded
    if collection.count() >= len(QUESTION_BANK) and not force:
        return collection.count()

    # Use default chromadb embedding (sentence-transformers all-MiniLM-L6-v2)
    documents = []
    metadatas = []
    ids = []

    for i, q in enumerate(QUESTION_BANK):
        # Build searchable text — combines question + skill + role for richer retrieval
        doc_text = (
            f"{q['question']} "
            f"[skill: {q['skill']}] "
            f"[role: {q['role']}] "
            f"[type: {q['type']}]"
        )
        documents.append(doc_text)
        metadatas.append({
            "question": q["question"],
            "skill": q["skill"],
            "type": q["type"],
            "difficulty": q["difficulty"],
            "role": q["role"],
        })
        ids.append(f"q_{i:04d}")

    # Upsert in batches of 50
    batch_size = 50
    for start in range(0, len(documents), batch_size):
        end = start + batch_size
        collection.upsert(
            documents=documents[start:end],
            metadatas=metadatas[start:end],
            ids=ids[start:end],
        )

    return collection.count()


def retrieve_relevant_questions(
    skills: List[str],
    job_role: str,
    job_description: str,
    interview_type: str = "mixed",
    n_results: int = 5,
) -> List[Dict]:
    """
    RAG Retrieval — find the most relevant expert questions for this candidate.

    Query is built from:
      - Candidate skills (from parsed resume)
      - Job role
      - Key phrases from JD

    Returns top-n questions with metadata.
    """
    collection = get_collection()

    if collection.count() == 0:
        seed_question_bank()

    # Build retrieval query — richer query = better retrieval
    skills_text = ", ".join(skills[:8]) if skills else ""
    jd_snippet = job_description[:300] if job_description else ""

    query = (
        f"{job_role} interview questions for skills: {skills_text}. "
        f"Job context: {jd_snippet}"
    )

    # Apply type filter for hr vs technical
    where_filter = None
    if interview_type == "technical":
        where_filter = {"type": {"$eq": "technical"}}
    elif interview_type == "hr":
        where_filter = {"type": {"$eq": "behavioral"}}

    results = collection.query(
        query_texts=[query],
        n_results=min(n_results, collection.count()),
        where=where_filter,
        include=["metadatas", "distances", "documents"],
    )

    retrieved = []
    if results and results["metadatas"] and results["metadatas"][0]:
        for meta, distance in zip(
            results["metadatas"][0],
            results["distances"][0],
        ):
            # Convert cosine distance to similarity score (0-1)
            similarity = round(1 - distance, 3)
            retrieved.append({
                "question": meta.get("question", ""),
                "skill": meta.get("skill", ""),
                "type": meta.get("type", "technical"),
                "difficulty": meta.get("difficulty", "medium"),
                "role": meta.get("role", ""),
                "similarity_score": similarity,
            })

    return retrieved


def format_retrieved_for_prompt(retrieved_questions: List[Dict]) -> str:
    """
    Format retrieved questions into a string block for injection into
    the LangGraph question generator prompt.
    """
    if not retrieved_questions:
        return "No expert questions retrieved."

    lines = ["Expert questions retrieved from knowledge base (use as inspiration, adapt to this specific candidate):"]
    for i, q in enumerate(retrieved_questions, 1):
        lines.append(
            f"{i}. [{q['skill']} | {q['difficulty']}] {q['question']}"
        )
    return "\n".join(lines)


def get_bank_stats() -> Dict:
    """Return stats about the question bank — useful for health checks."""
    collection = get_collection()
    count = collection.count()

    skill_counts: Dict[str, int] = {}
    for q in QUESTION_BANK:
        s = q["skill"]
        skill_counts[s] = skill_counts.get(s, 0) + 1

    return {
        "total_questions": count,
        "seeded": count > 0,
        "skills_covered": len(skill_counts),
        "skill_breakdown": skill_counts,
    }
