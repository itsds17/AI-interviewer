"""
Resume Parser Service — powered by LangChain.

LangChain components:
  - ChatOpenAI (LLM)
  - ChatPromptTemplate (from prompts.py)
  - JsonOutputParser (structured output)
  - RunnableWithFallbacks (resilience)
"""

import re
import io
from pathlib import Path
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from app.agents.prompts import RESUME_PARSER_PROMPT
from app.core.config import settings

try:
    import pdfplumber
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

try:
    from docx import Document
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False


# ─── Text Extraction ─────────────────────────────────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    if not PDF_SUPPORT:
        raise RuntimeError("pdfplumber not installed. Run: pip install pdfplumber")
    text = ""
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text += (page.extract_text() or "") + "\n"
    return text.strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    if not DOCX_SUPPORT:
        raise RuntimeError("python-docx not installed. Run: pip install python-docx")
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join([para.text for para in doc.paragraphs]).strip()


# ─── LangChain Resume Parser ─────────────────────────────────────────────────

async def parse_resume_with_langchain(raw_text: str) -> dict:
    """
    LangChain chain: RESUME_PARSER_PROMPT | ChatOpenAI | JsonOutputParser
    Uses RunnableWithFallbacks for resilience.
    """
    llm_primary = ChatOpenAI(
        model="gpt-4o",
        temperature=0.0,       # deterministic — parsing, not creative
        api_key=settings.OPENAI_API_KEY,
        max_tokens=2000,
    )

    llm_fallback = ChatOpenAI(
        model="gpt-4o",
        temperature=0.0,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=2000,
    )

    parser = JsonOutputParser()

    # Primary chain
    chain = RESUME_PARSER_PROMPT | llm_primary | parser

    # Fallback chain — retries with same model on parse failure
    fallback_chain = RESUME_PARSER_PROMPT | llm_fallback | parser

    chain_with_fallback = chain.with_fallbacks([fallback_chain])

    result = await chain_with_fallback.ainvoke({"raw_text": raw_text})
    return result


def fallback_parse_resume(raw_text: str) -> dict:
    """Regex-based fallback parser — zero AI, works offline."""
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}', raw_text)
    phone_match = re.search(r'[\+\(]?[1-9][0-9 .\-\(\)]{8,}[0-9]', raw_text)

    common_skills = [
        "Python", "JavaScript", "TypeScript", "React", "Node.js", "FastAPI",
        "Django", "Flask", "SQL", "PostgreSQL", "MongoDB", "Redis",
        "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Git",
        "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
        "LangChain", "LangGraph", "OpenAI", "GPT-4", "Whisper",
        "RAG", "LLM", "Prompt Engineering", "Java", "C++", "Go",
    ]
    found_skills = [s for s in common_skills if s.lower() in raw_text.lower()]
    lines = raw_text.split('\n')
    name = lines[0].strip() if lines else "Unknown"

    return {
        "name": name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
        "summary": None,
        "skills": found_skills,
        "education": [],
        "experience": [],
        "projects": [],
    }


async def parse_resume(file_bytes: bytes, filename: str) -> dict:
    """
    Main entry point:
    1. Extract raw text from PDF / DOCX / TXT
    2. Parse with LangChain (GPT-4o)
    3. Fall back to regex if AI unavailable
    """
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        raw_text = extract_text_from_pdf(file_bytes)
    elif ext in [".docx", ".doc"]:
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raw_text = file_bytes.decode("utf-8", errors="ignore")

    if settings.OPENAI_API_KEY:
        try:
            parsed = await parse_resume_with_langchain(raw_text)
            return {"parsed": parsed, "raw_text": raw_text}
        except Exception as e:
            print(f"LangChain resume parsing failed, using regex fallback: {e}")

    parsed = fallback_parse_resume(raw_text)
    return {"parsed": parsed, "raw_text": raw_text}
