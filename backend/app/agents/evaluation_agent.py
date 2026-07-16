"""
Evaluation Agent — powered by LangChain + LangGraph.

Two LangGraph pipelines:
1. AnswerEvaluator: Evaluates a single answer (Technical + Communication + Confidence scores)
2. ReportGenerator: Aggregates all Q&A into a final hiring report

LangChain components:
  - ChatOpenAI with structured output
  - ChatPromptTemplate from prompts.py
  - JsonOutputParser
  - RunnableWithFallbacks for resilience
"""

import json
from typing import Dict, Optional, List, TypedDict
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from langgraph.graph import StateGraph, END, START
from app.agents.prompts import EVALUATION_PROMPT, REPORT_PROMPT
from app.core.config import settings
from app.finetuning.finetune_evaluator import get_evaluator_model, get_evaluator_system_prompt, FINETUNED_USER_TEMPLATE
from langchain_core.prompts import ChatPromptTemplate


# ─── LLM Factory ────────────────────────────────────────────────────────────

def get_llm(temperature: float = 0.2) -> ChatOpenAI:
    """Low temperature for evaluation — we want consistent, objective scoring."""
    return ChatOpenAI(
        model="gpt-4o",
        temperature=temperature,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=800,
    )


# ─── Answer Evaluation Graph ─────────────────────────────────────────────────

class EvalState(TypedDict):
    question: str
    answer: str
    skill_tested: str
    question_type: str
    result: dict
    error: Optional[str]


async def run_evaluation_node(state: EvalState) -> EvalState:
    """Node: Run LangChain evaluation chain — uses fine-tuned model if configured."""
    model_id = get_evaluator_model()
    system_prompt = get_evaluator_system_prompt()

    llm = ChatOpenAI(
        model=model_id,
        temperature=0.2,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=800,
    )
    parser = JsonOutputParser()

    # Build prompt — shorter if fine-tuned model, full rubric if base model
    is_finetuned = model_id != "gpt-4o"
    if is_finetuned:
        # Fine-tuned model uses shorter prompt — rubric is in the weights
        eval_prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", FINETUNED_USER_TEMPLATE),
        ])
    else:
        eval_prompt = EVALUATION_PROMPT

    chain = eval_prompt | llm | parser
    fallback_llm = ChatOpenAI(model="gpt-4o", temperature=0.0, api_key=settings.OPENAI_API_KEY, max_tokens=800)
    fallback_chain = EVALUATION_PROMPT | fallback_llm | parser
    chain_with_fallback = chain.with_fallbacks([fallback_chain])

    try:
        result = await chain_with_fallback.ainvoke({
            "question": state["question"],
            "answer": state["answer"],
            "skill_tested": state["skill_tested"],
            "question_type": state["question_type"],
            "skill": state["skill_tested"],
        })
        state["result"] = result
    except Exception as e:
        state["error"] = str(e)
        state["result"] = get_fallback_scores(state["answer"])

    return state


def validate_eval_node(state: EvalState) -> EvalState:
    """Node: Ensure scores are within 0-10 bounds."""
    result = state.get("result", {})
    for key in ["technical_score", "communication_score", "confidence_score"]:
        val = result.get(key)
        if val is not None:
            result[key] = round(max(0.0, min(10.0, float(val))), 1)
    state["result"] = result
    return state


def build_eval_graph():
    graph = StateGraph(EvalState)
    graph.add_node("evaluate", run_evaluation_node)
    graph.add_node("validate", validate_eval_node)
    graph.add_edge(START, "evaluate")
    graph.add_edge("evaluate", "validate")
    graph.add_edge("validate", END)
    return graph.compile()


_eval_graph = None

def get_eval_graph():
    global _eval_graph
    if _eval_graph is None:
        _eval_graph = build_eval_graph()
    return _eval_graph


async def evaluate_answer(
    question: str,
    answer: str,
    skill_tested: str,
    question_type: str,
) -> Dict:
    """
    Evaluate a single candidate answer using LangGraph EvalState pipeline.
    Returns: technical_score, communication_score, confidence_score, feedback, etc.
    """
    graph = get_eval_graph()

    final = await graph.ainvoke({
        "question": question,
        "answer": answer,
        "skill_tested": skill_tested,
        "question_type": question_type,
        "result": {},
        "error": None,
    })

    return final["result"]


# ─── Final Report Graph ──────────────────────────────────────────────────────

class ReportState(TypedDict):
    job_role: str
    parsed_resume: dict
    questions_and_answers: List[Dict]
    proctoring_flags: List[Dict]
    qa_text: str
    proctoring_summary: str
    report: dict
    error: Optional[str]


def build_report_context_node(state: ReportState) -> ReportState:
    """Node 1: Format Q&A transcript and proctoring summary for the prompt."""

    # Format Q&A transcript
    qa_text = ""
    for i, qa in enumerate(state["questions_and_answers"]):
        qa_text += (
            f"Q{i+1} [{qa.get('question_type','').upper()} | {qa.get('skill_tested','')}]: "
            f"{qa.get('question', '')}\n"
            f"Answer: {qa.get('answer', 'No answer provided')}\n"
            f"Scores → Technical: {qa.get('technical_score', 'N/A')} | "
            f"Communication: {qa.get('communication_score', 'N/A')} | "
            f"Confidence: {qa.get('confidence_score', 'N/A')}\n"
            f"{'─' * 60}\n"
        )

    # Format proctoring events
    flags = state.get("proctoring_flags", [])
    if flags:
        flag_counts: Dict[str, int] = {}
        for f in flags:
            k = f.get("event_type", "unknown")
            flag_counts[k] = flag_counts.get(k, 0) + 1
        proctoring_summary = (
            f"Proctoring detected {len(flags)} total events: "
            + ", ".join(f"{k}: {v}x" for k, v in flag_counts.items())
            + ". Factor integrity concerns into your assessment if severe."
        )
    else:
        proctoring_summary = "No proctoring flags. Clean session."

    state["qa_text"] = qa_text
    state["proctoring_summary"] = proctoring_summary
    return state


async def generate_report_node(state: ReportState) -> ReportState:
    """Node 2: Call GPT-4o to generate the full hiring report."""
    resume = state["parsed_resume"]
    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0.2,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=2500,
    )
    parser = JsonOutputParser()
    chain = REPORT_PROMPT | llm | parser

    fallback_llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0.0,
        api_key=settings.OPENAI_API_KEY,
        max_tokens=2500,
    )
    fallback_chain = REPORT_PROMPT | fallback_llm | parser
    chain_with_fallback = chain.with_fallbacks([fallback_chain])

    try:
        report = await chain_with_fallback.ainvoke({
            "candidate_name": resume.get("name", "Candidate"),
            "job_role": state["job_role"],
            "skills": ", ".join(resume.get("skills", [])[:10]),
            "qa_text": state["qa_text"],
            "proctoring_summary": state["proctoring_summary"],
        })
        state["report"] = report
    except Exception as e:
        state["error"] = str(e)
        state["report"] = _fallback_report(state)

    return state


def validate_report_node(state: ReportState) -> ReportState:
    """Node 3: Clamp all scores and ensure required fields exist."""
    report = state.get("report", {})

    score_keys = [
        "technical_score", "communication_score",
        "confidence_score", "problem_solving_score", "overall_score"
    ]
    for key in score_keys:
        val = report.get(key)
        if val is not None:
            report[key] = round(max(0.0, min(10.0, float(val))), 1)

    valid_recs = {"Strong Hire", "Hire", "Maybe", "No Hire"}
    if report.get("recommendation") not in valid_recs:
        report["recommendation"] = "Maybe"

    report.setdefault("strengths", [])
    report.setdefault("weaknesses", [])
    report.setdefault("skill_scores", {})
    report.setdefault("detailed_feedback", "")
    report.setdefault("red_flags", [])

    state["report"] = report
    return state


def build_report_graph():
    graph = StateGraph(ReportState)
    graph.add_node("build_context", build_report_context_node)
    graph.add_node("generate_report", generate_report_node)
    graph.add_node("validate_report", validate_report_node)
    graph.add_edge(START, "build_context")
    graph.add_edge("build_context", "generate_report")
    graph.add_edge("generate_report", "validate_report")
    graph.add_edge("validate_report", END)
    return graph.compile()


_report_graph = None

def get_report_graph():
    global _report_graph
    if _report_graph is None:
        _report_graph = build_report_graph()
    return _report_graph


async def generate_final_report(
    job_role: str,
    parsed_resume: dict,
    questions_and_answers: List[Dict],
    proctoring_flags: Optional[List[Dict]] = None,
) -> Dict:
    """
    Run the LangGraph ReportState pipeline to generate full hiring report.
    """
    graph = get_report_graph()

    final = await graph.ainvoke({
        "job_role": job_role,
        "parsed_resume": parsed_resume,
        "questions_and_answers": questions_and_answers,
        "proctoring_flags": proctoring_flags or [],
        "qa_text": "",
        "proctoring_summary": "",
        "report": {},
        "error": None,
    })

    return final["report"]


# ─── Fallbacks ───────────────────────────────────────────────────────────────

def get_fallback_scores(answer: str) -> Dict:
    """Heuristic scores when AI evaluation completely fails."""
    word_count = len(answer.split())
    base = round(min(word_count / 50 * 7, 8.5), 1)
    return {
        "technical_score": base,
        "communication_score": round(base * 0.9, 1),
        "confidence_score": round(base * 0.85, 1),
        "feedback": "Answer recorded. AI evaluation temporarily unavailable.",
        "key_points_covered": [],
        "missing_points": [],
        "improvement_tip": "Provide detailed, structured answers for better AI scoring.",
    }


def _fallback_report(state: ReportState) -> Dict:
    """Compute averaged report from individual scores when full AI report fails."""
    qas = state.get("questions_and_answers", [])
    tech = [q.get("technical_score") for q in qas if q.get("technical_score")]
    comm = [q.get("communication_score") for q in qas if q.get("communication_score")]
    conf = [q.get("confidence_score") for q in qas if q.get("confidence_score")]

    avg = lambda lst: round(sum(lst) / len(lst), 1) if lst else 5.0
    t, c, cf = avg(tech), avg(comm), avg(conf)
    overall = round((t + c + cf) / 3, 1)

    rec = "Strong Hire" if overall >= 8 else "Hire" if overall >= 7 else "Maybe" if overall >= 5.5 else "No Hire"

    return {
        "technical_score": t,
        "communication_score": c,
        "confidence_score": cf,
        "problem_solving_score": t,
        "overall_score": overall,
        "recommendation": rec,
        "recommendation_reasoning": "Computed from individual answer scores.",
        "strengths": ["Completed the full interview"],
        "weaknesses": ["Detailed AI analysis unavailable"],
        "skill_scores": {},
        "detailed_feedback": "Report generated from aggregated per-question scores. AI report generation encountered an error.",
        "red_flags": [],
        "hiring_recommendation": {
            "level": rec,
            "confidence": "Low",
            "suggested_role_fit": state.get("job_role", ""),
        },
    }
