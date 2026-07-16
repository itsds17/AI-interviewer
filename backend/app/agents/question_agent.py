"""
Question Generator Agent — powered by LangChain + LangGraph.

Flow (LangGraph StatefulGraph):
  START → build_context → generate_questions → validate_output → END

LangChain components used:
  - ChatOpenAI (LLM wrapper)
  - ChatPromptTemplate (prompt engineering)
  - JsonOutputParser (structured output)
  - RunnableWithFallbacks (auto-retry on failure)
"""

import json
from typing import List, Dict, Optional, TypedDict, Annotated
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.runnables import RunnableLambda
from langgraph.graph import StateGraph, END, START
from app.agents.prompts import QUESTION_GENERATOR_PROMPT, FOLLOWUP_PROMPT
from app.core.config import settings
from app.services.rag_service import retrieve_relevant_questions, format_retrieved_for_prompt, seed_question_bank


# ─── LangGraph State ────────────────────────────────────────────────────────

class QuestionGenState(TypedDict):
    parsed_resume: dict
    job_role: str
    job_description: str
    interview_type: str
    num_questions: int
    context: dict
    retrieved_questions: list   # RAG retrieved questions from ChromaDB
    questions: list
    error: Optional[str]


# ─── LLM Setup ──────────────────────────────────────────────────────────────

def get_llm(temperature: float = 0.7) -> ChatOpenAI:
    return ChatOpenAI(
        model="gpt-4o",
        temperature=temperature,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=3000,
    )


# ─── LangGraph Nodes ────────────────────────────────────────────────────────

def build_context_node(state: QuestionGenState) -> QuestionGenState:
    """Node 1: Extract and format context from resume + JD. Includes RAG retrieved questions."""
    resume = state["parsed_resume"]

    skills = ", ".join(resume.get("skills", [])[:15]) or "Not specified"

    experience_summary = ""
    for exp in resume.get("experience", [])[:3]:
        experience_summary += (
            f"- {exp.get('title', 'Unknown')} at {exp.get('company', 'Unknown')}: "
            f"{exp.get('description', '')[:200]}\n"
        )
    if not experience_summary:
        experience_summary = "No experience listed"

    projects_summary = ""
    for proj in resume.get("projects", [])[:3]:
        tech = ", ".join(proj.get("tech_stack", []))
        projects_summary += (
            f"- {proj.get('name', 'Unknown')} [{tech}]: "
            f"{proj.get('description', '')[:200]}\n"
        )
    if not projects_summary:
        projects_summary = "No projects listed"

    jd = state.get("job_description") or "No job description provided."

    # ── RAG Retrieval ──────────────────────────────────────────────────────
    # Retrieve top-5 expert questions from ChromaDB based on skills + JD
    try:
        retrieved = retrieve_relevant_questions(
            skills=resume.get("skills", []),
            job_role=state["job_role"],
            job_description=jd,
            interview_type=state["interview_type"],
            n_results=5,
        )
        state["retrieved_questions"] = retrieved
        retrieved_text = format_retrieved_for_prompt(retrieved)
    except Exception as e:
        print(f"RAG retrieval failed (non-critical): {e}")
        state["retrieved_questions"] = []
        retrieved_text = "Expert question bank unavailable — generating from scratch."
    # ──────────────────────────────────────────────────────────────────────

    state["context"] = {
        "candidate_name": resume.get("name", "Candidate"),
        "skills": skills,
        "experience_summary": experience_summary,
        "projects_summary": projects_summary,
        "job_role": state["job_role"],
        "interview_type": state["interview_type"],
        "job_description": jd[:2000],
        "num_questions": state["num_questions"],
        "retrieved_questions": retrieved_text,   # RAG context injected here
    }
    return state


async def generate_questions_node(state: QuestionGenState) -> QuestionGenState:
    """Node 2: Call GPT-4o via LangChain chain to generate questions."""

    # LangChain chain: Prompt → LLM → JSON Parser
    llm = get_llm(temperature=0.7)
    parser = JsonOutputParser()

    chain = QUESTION_GENERATOR_PROMPT | llm | parser

    # Fallback chain with lower temperature if first attempt fails
    fallback_llm = get_llm(temperature=0.3)
    fallback_chain = QUESTION_GENERATOR_PROMPT | fallback_llm | parser

    chain_with_fallback = chain.with_fallbacks([fallback_chain])

    try:
        questions = await chain_with_fallback.ainvoke(state["context"])
        if isinstance(questions, list):
            state["questions"] = questions
        else:
            state["error"] = "Output was not a list"
            state["questions"] = []
    except Exception as e:
        state["error"] = str(e)
        state["questions"] = []

    return state


def validate_output_node(state: QuestionGenState) -> QuestionGenState:
    """Node 3: Validate and clean the generated questions."""
    questions = state.get("questions", [])
    validated = []

    for i, q in enumerate(questions):
        if not isinstance(q, dict):
            continue
        if not q.get("question_text"):
            continue

        # Ensure all required fields exist with defaults
        validated.append({
            "question_text": q.get("question_text", ""),
            "question_type": q.get("question_type", "general"),
            "skill_tested": q.get("skill_tested", "general"),
            "difficulty": q.get("difficulty", "medium"),
            "order_index": q.get("order_index", i),
        })

    state["questions"] = validated
    return state


def should_fallback(state: QuestionGenState) -> str:
    """Router: if no questions generated, go to fallback."""
    if not state.get("questions"):
        return "fallback"
    return END


def fallback_node(state: QuestionGenState) -> QuestionGenState:
    """Fallback: return hardcoded questions if AI fails."""
    state["questions"] = get_fallback_questions(state["job_role"])
    return state


# ─── Build LangGraph ────────────────────────────────────────────────────────

def build_question_graph() -> StateGraph:
    graph = StateGraph(QuestionGenState)

    graph.add_node("build_context", build_context_node)
    graph.add_node("generate_questions", generate_questions_node)
    graph.add_node("validate_output", validate_output_node)
    graph.add_node("fallback", fallback_node)

    graph.add_edge(START, "build_context")
    graph.add_edge("build_context", "generate_questions")
    graph.add_edge("generate_questions", "validate_output")
    graph.add_conditional_edges("validate_output", should_fallback)
    graph.add_edge("fallback", END)

    return graph.compile()


# Compiled graph — reused across requests
_question_graph = None

def get_question_graph():
    global _question_graph
    if _question_graph is None:
        _question_graph = build_question_graph()
    return _question_graph


# ─── Public API ─────────────────────────────────────────────────────────────

async def generate_interview_questions(
    parsed_resume: dict,
    job_role: str,
    job_description: Optional[str],
    interview_type: str = "mixed",
    num_questions: int = 10,
) -> List[Dict]:
    """
    Main entry point. Runs LangGraph pipeline:
    build_context → generate_questions → validate_output → (fallback if needed)
    """
    graph = get_question_graph()

    initial_state: QuestionGenState = {
        "parsed_resume": parsed_resume,
        "job_role": job_role,
        "job_description": job_description or "",
        "interview_type": interview_type,
        "num_questions": num_questions,
        "context": {},
        "retrieved_questions": [],
        "questions": [],
        "error": None,
    }

    final_state = await graph.ainvoke(initial_state)
    return final_state["questions"]


async def generate_followup_question(
    original_question: str,
    candidate_answer: str,
    skill_being_tested: str,
    conversation_history: Optional[List[Dict]] = None,
) -> str:
    """
    Follow-up Agent: LangChain chain that generates one probing follow-up.
    Uses conversation history as context window.
    """
    llm = get_llm(temperature=0.8)

    # Build history section
    history_section = ""
    if conversation_history:
        history_section = "Recent conversation context:\n"
        for item in conversation_history[-3:]:
            history_section += f"Q: {item['question']}\nA: {item['answer']}\n\n"

    # LangChain chain: Prompt → LLM → String output
    chain = FOLLOWUP_PROMPT | llm

    response = await chain.ainvoke({
        "original_question": original_question,
        "skill_tested": skill_being_tested,
        "candidate_answer": candidate_answer,
        "history_section": history_section,
    })

    return response.content.strip()


def get_fallback_questions(job_role: str) -> List[Dict]:
    """Hardcoded fallback questions when AI is completely unavailable."""
    return [
        {
            "question_text": f"Tell me about yourself and what drew you to the {job_role} role.",
            "question_type": "behavioral",
            "skill_tested": "communication",
            "difficulty": "easy",
            "order_index": 0,
        },
        {
            "question_text": "Walk me through the most technically challenging project you have built. What problem did it solve?",
            "question_type": "technical",
            "skill_tested": "problem-solving",
            "difficulty": "easy",
            "order_index": 1,
        },
        {
            "question_text": "How do you approach designing a system that needs to scale from 100 to 1 million users?",
            "question_type": "technical",
            "skill_tested": "system-design",
            "difficulty": "medium",
            "order_index": 2,
        },
        {
            "question_text": "Explain how you would implement a RAG (Retrieval Augmented Generation) pipeline from scratch.",
            "question_type": "technical",
            "skill_tested": "LLM / RAG",
            "difficulty": "medium",
            "order_index": 3,
        },
        {
            "question_text": "Describe a situation where you had to make a technical decision with incomplete information. What was your process?",
            "question_type": "behavioral",
            "skill_tested": "decision-making",
            "difficulty": "medium",
            "order_index": 4,
        },
        {
            "question_text": "How do you evaluate and choose between different LLM providers or models for a production use case?",
            "question_type": "technical",
            "skill_tested": "LLM evaluation",
            "difficulty": "medium",
            "order_index": 5,
        },
        {
            "question_text": "Tell me about a time your code failed in production. What happened, and how did you fix it?",
            "question_type": "behavioral",
            "skill_tested": "debugging",
            "difficulty": "medium",
            "order_index": 6,
        },
        {
            "question_text": "How would you design a prompt evaluation framework to measure whether your prompts are performing well over time?",
            "question_type": "technical",
            "skill_tested": "prompt engineering",
            "difficulty": "hard",
            "order_index": 7,
        },
        {
            "question_text": "Design an AI-powered system that can interview candidates automatically. What are the key components and failure modes?",
            "question_type": "technical",
            "skill_tested": "system-design",
            "difficulty": "hard",
            "order_index": 8,
        },
        {
            "question_text": "Where do you see the biggest unsolved problems in AI engineering today, and where do you want to grow in the next 2 years?",
            "question_type": "behavioral",
            "skill_tested": "vision",
            "difficulty": "easy",
            "order_index": 9,
        },
    ]
