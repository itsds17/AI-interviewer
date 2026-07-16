"""
Fine-Tuning Module for the Evaluation Agent.

PURPOSE:
  The evaluation agent currently explains its full scoring rubric in every
  prompt call. After fine-tuning, the model has the rubric baked into its
  weights — prompts become shorter, scoring becomes more consistent, and
  cost per evaluation drops significantly.

WHAT GETS FINE-TUNED:
  - Model: gpt-4o-mini (cheaper to fine-tune than gpt-4o, still excellent)
  - Task: Score a candidate answer → return JSON with scores + feedback
  - Dataset format: OpenAI JSONL (system + user + assistant messages)

HOW TO USE:
  Step 1 — Build dataset from your existing interview data:
    python -m app.finetuning.finetune_evaluator build-dataset

  Step 2 — Upload and start fine-tuning job:
    python -m app.finetuning.finetune_evaluator train

  Step 3 — Update FINE_TUNED_MODEL_ID in .env after job completes

FINE-TUNED MODEL PROMPT (shorter — rubric no longer needed):
  "Evaluate this interview answer. Return JSON with scores."
  vs
  ORIGINAL PROMPT: 40+ lines explaining the full rubric

This is the difference between prompt engineering and fine-tuning:
  - Prompt engineering: tell the model HOW to behave every call
  - Fine-tuning: model already KNOWS how to behave from training
"""

import json
import os
import asyncio
from typing import List, Dict, Optional
from pathlib import Path
import openai
from app.core.config import settings

DATASET_PATH = "finetuning_data/evaluation_dataset.jsonl"
FINE_TUNED_MODEL_ENV_KEY = "FINE_TUNED_EVALUATOR_MODEL"


# ─── Shorter prompt used AFTER fine-tuning ───────────────────────────────────
# The model already knows the rubric — no need to explain it every call

FINETUNED_SYSTEM_PROMPT = """You are a calibrated interview evaluator. \
Score the candidate's answer and return a JSON object with \
technical_score, communication_score, confidence_score (all 0-10), \
feedback, key_points_covered, missing_points, and improvement_tip."""

FINETUNED_USER_TEMPLATE = """Question: {question}
Skill: {skill}
Type: {question_type}
Answer: {answer}"""


# ─── Dataset Builder ─────────────────────────────────────────────────────────

def build_training_example(
    question: str,
    skill: str,
    question_type: str,
    answer: str,
    scores: Dict,
) -> Dict:
    """
    Build one JSONL training example in OpenAI fine-tuning format.

    Format:
    {
      "messages": [
        {"role": "system", "content": "..."},
        {"role": "user", "content": "..."},
        {"role": "assistant", "content": "{json scores}"}
      ]
    }
    """
    assistant_output = json.dumps({
        "technical_score": scores.get("technical_score", 7.0),
        "communication_score": scores.get("communication_score", 7.0),
        "confidence_score": scores.get("confidence_score", 7.0),
        "feedback": scores.get("feedback", ""),
        "key_points_covered": scores.get("key_points_covered", []),
        "missing_points": scores.get("missing_points", []),
        "improvement_tip": scores.get("improvement_tip", ""),
    }, ensure_ascii=False)

    return {
        "messages": [
            {"role": "system", "content": FINETUNED_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": FINETUNED_USER_TEMPLATE.format(
                    question=question,
                    skill=skill,
                    question_type=question_type,
                    answer=answer,
                ),
            },
            {"role": "assistant", "content": assistant_output},
        ]
    }


# Curated seed examples — high quality human-verified training data
SEED_TRAINING_EXAMPLES = [
    {
        "question": "Explain how self-attention works in a transformer.",
        "skill": "LLM",
        "question_type": "technical",
        "answer": "Self-attention computes a weighted sum of all tokens in the sequence. For each token, we compute query, key, and value vectors. The attention score between two tokens is the dot product of their query and key vectors, scaled by the square root of the dimension, then softmaxed. This gives us attention weights that determine how much each token attends to every other token. The output is the weighted sum of value vectors.",
        "scores": {
            "technical_score": 9.0,
            "communication_score": 8.5,
            "confidence_score": 9.0,
            "feedback": "Excellent answer — correctly described the Q/K/V mechanism, scaling factor, and softmax. Mentioned the weighted sum of values clearly.",
            "key_points_covered": ["Q/K/V vectors", "dot product attention", "softmax", "scaling", "weighted sum"],
            "missing_points": ["multi-head attention", "positional encoding interaction"],
            "improvement_tip": "Mention multi-head attention to show awareness of parallelism in practice.",
        },
    },
    {
        "question": "Explain how self-attention works in a transformer.",
        "skill": "LLM",
        "question_type": "technical",
        "answer": "Self-attention allows the model to look at other words when processing a word. It helps the model understand context.",
        "scores": {
            "technical_score": 3.0,
            "communication_score": 6.0,
            "confidence_score": 4.0,
            "feedback": "Too vague — correctly identified the high-level purpose but completely missed the Q/K/V mechanism, dot product computation, and softmax. This is a surface-level answer.",
            "key_points_covered": ["context awareness"],
            "missing_points": ["Q/K/V vectors", "dot product", "softmax", "scaling factor", "weighted sum of values"],
            "improvement_tip": "Study the original 'Attention is All You Need' paper — focus on equations 1 and 2.",
        },
    },
    {
        "question": "What chunking strategy would you use for a RAG system over legal documents?",
        "skill": "RAG",
        "question_type": "technical",
        "answer": "For legal documents I'd use semantic chunking rather than fixed-size chunking because legal text has natural section boundaries like clauses and subsections. I'd split on those boundaries using a hierarchical approach — first split by section, then recursively split large sections with 256-512 token chunks and 50-token overlap. The overlap prevents context loss at boundaries. I'd also store metadata like document name, section number, and date so retrieval can filter by document type.",
        "scores": {
            "technical_score": 9.0,
            "communication_score": 9.0,
            "confidence_score": 8.5,
            "feedback": "Outstanding answer — correctly identified semantic chunking for legal docs, explained hierarchical splitting, specified chunk size and overlap with reasoning, and added metadata filtering which shows production thinking.",
            "key_points_covered": ["semantic chunking", "hierarchical splitting", "chunk overlap", "metadata storage", "section-aware splitting"],
            "missing_points": ["re-ranking for precision"],
            "improvement_tip": "Mention cross-encoder re-ranking to further improve retrieval precision for legal edge cases.",
        },
    },
    {
        "question": "Tell me about yourself.",
        "skill": "Communication",
        "question_type": "behavioral",
        "answer": "I am an AI engineer with 2 years of experience building LLM-powered applications. I recently built an AI interview platform using LangChain and LangGraph that automates candidate evaluation using GPT-4o. Before that I worked on a RAG-based customer support chatbot. I am passionate about agentic AI systems and want to work on problems where AI can reduce repetitive human work.",
        "scores": {
            "technical_score": 7.0,
            "communication_score": 8.5,
            "confidence_score": 8.0,
            "feedback": "Clear, structured, and specific. Named actual technologies and projects which is much better than vague descriptions. Good passion statement at the end.",
            "key_points_covered": ["relevant experience", "specific projects", "technologies", "motivation"],
            "missing_points": ["career trajectory / what they want next"],
            "improvement_tip": "End with what specifically excites you about this role to create a natural bridge to the next question.",
        },
    },
    {
        "question": "When would you use fine-tuning vs prompt engineering?",
        "skill": "Fine-tuning",
        "question_type": "technical",
        "answer": "Prompt engineering is faster and cheaper — you just iterate on the prompt without any training cost. Fine-tuning makes sense when you have a consistent task that you call thousands of times per day, you have high quality labeled data, and prompts are getting too long or inconsistent. Specifically I'd fine-tune when I need consistent JSON output format, domain-specific tone, or when the rubric is complex enough that explaining it in every prompt is expensive and unreliable.",
        "scores": {
            "technical_score": 8.5,
            "communication_score": 8.0,
            "confidence_score": 8.5,
            "feedback": "Strong answer — correctly identified cost, consistency, and data availability as the key decision factors. The mention of JSON output consistency and complex rubrics shows practical production experience.",
            "key_points_covered": ["cost tradeoff", "data requirements", "consistency benefit", "prompt length reduction"],
            "missing_points": ["LoRA / parameter efficient fine-tuning", "catastrophic forgetting risk"],
            "improvement_tip": "Mention LoRA for memory-efficient fine-tuning on limited hardware to show awareness of practical constraints.",
        },
    },
]


async def generate_synthetic_training_data(n_examples: int = 50) -> List[Dict]:
    """
    Use GPT-4o to generate additional synthetic training examples.
    This bootstraps the dataset before you have real interview data.
    """
    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    prompt = f"""Generate {n_examples} diverse interview Q&A evaluation examples for fine-tuning an AI evaluator.

Cover these skills: LLM, RAG, LangChain, Prompt Engineering, FastAPI, System Design, Python, Behavioral.
Include both strong answers (score 8-10) and weak answers (score 2-5).

Return a JSON array where each item has:
{{
  "question": "...",
  "skill": "...",
  "question_type": "technical|behavioral",
  "answer": "...",
  "scores": {{
    "technical_score": 7.5,
    "communication_score": 8.0,
    "confidence_score": 7.0,
    "feedback": "specific feedback referencing the answer",
    "key_points_covered": ["point1", "point2"],
    "missing_points": ["missing1"],
    "improvement_tip": "one actionable tip"
  }}
}}

Return ONLY the JSON array. No markdown."""

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.8,
        max_tokens=8000,
    )

    raw = response.choices[0].message.content.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


def build_dataset(output_path: str = DATASET_PATH, n_synthetic: int = 50):
    """
    Build the full fine-tuning dataset:
    1. Start with curated seed examples
    2. Generate synthetic examples with GPT-4o
    3. Save as JSONL file for OpenAI fine-tuning upload
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    all_examples = []

    # Add seed examples
    for ex in SEED_TRAINING_EXAMPLES:
        all_examples.append(build_training_example(
            question=ex["question"],
            skill=ex["skill"],
            question_type=ex["question_type"],
            answer=ex["answer"],
            scores=ex["scores"],
        ))

    # Generate synthetic examples
    if settings.OPENAI_API_KEY and n_synthetic > 0:
        try:
            synthetic = asyncio.run(generate_synthetic_training_data(n_synthetic))
            for ex in synthetic:
                all_examples.append(build_training_example(
                    question=ex.get("question", ""),
                    skill=ex.get("skill", "general"),
                    question_type=ex.get("question_type", "technical"),
                    answer=ex.get("answer", ""),
                    scores=ex.get("scores", {}),
                ))
            print(f"Generated {len(synthetic)} synthetic examples")
        except Exception as e:
            print(f"Synthetic generation failed: {e}")

    # Write JSONL
    with open(output_path, "w", encoding="utf-8") as f:
        for example in all_examples:
            f.write(json.dumps(example, ensure_ascii=False) + "\n")

    print(f"Dataset saved: {len(all_examples)} examples → {output_path}")
    return output_path


async def start_finetuning_job(dataset_path: str = DATASET_PATH) -> str:
    """
    Upload dataset to OpenAI and start fine-tuning job.
    Returns the fine-tuning job ID.
    """
    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    # Upload file
    print("Uploading dataset to OpenAI...")
    with open(dataset_path, "rb") as f:
        file_response = await client.files.create(file=f, purpose="fine-tune")

    file_id = file_response.id
    print(f"File uploaded: {file_id}")

    # Start fine-tuning job
    print("Starting fine-tuning job on gpt-4o-mini...")
    job = await client.fine_tuning.jobs.create(
        training_file=file_id,
        model="gpt-4o-mini",          # cheaper than gpt-4o, still excellent
        hyperparameters={
            "n_epochs": 3,             # 3 epochs is standard for this task size
        },
        suffix="interview-evaluator",  # model name will be: gpt-4o-mini-interview-evaluator
    )

    print(f"Fine-tuning job started: {job.id}")
    print(f"Status: {job.status}")
    print(f"Add to .env when complete: FINE_TUNED_EVALUATOR_MODEL=ft:gpt-4o-mini:...:interview-evaluator:...")
    return job.id


async def check_job_status(job_id: str) -> Dict:
    """Check status of a fine-tuning job."""
    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    job = await client.fine_tuning.jobs.retrieve(job_id)
    return {
        "id": job.id,
        "status": job.status,
        "model": job.fine_tuned_model,
        "trained_tokens": job.trained_tokens,
        "error": job.error,
    }


# ─── Evaluator that uses fine-tuned model if available ───────────────────────

def get_evaluator_model() -> str:
    """
    Returns fine-tuned model ID if configured, otherwise falls back to gpt-4o.
    Set FINE_TUNED_EVALUATOR_MODEL in .env after fine-tuning completes.
    """
    fine_tuned = os.getenv(FINE_TUNED_MODEL_ENV_KEY)
    if fine_tuned:
        print(f"Using fine-tuned evaluator: {fine_tuned}")
        return fine_tuned
    return "gpt-4o"


def get_evaluator_system_prompt() -> str:
    """
    Returns shorter system prompt if using fine-tuned model,
    full rubric prompt if using base gpt-4o.
    """
    fine_tuned = os.getenv(FINE_TUNED_MODEL_ENV_KEY)
    if fine_tuned:
        # Fine-tuned model already knows the rubric — short prompt
        return FINETUNED_SYSTEM_PROMPT
    # Base model needs full rubric explanation
    from app.agents.prompts import EVALUATION_SYSTEM
    return EVALUATION_SYSTEM


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python -m app.finetuning.finetune_evaluator [build-dataset|train|status <job_id>]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "build-dataset":
        build_dataset()
    elif cmd == "train":
        path = build_dataset()
        asyncio.run(start_finetuning_job(path))
    elif cmd == "status" and len(sys.argv) == 3:
        result = asyncio.run(check_job_status(sys.argv[2]))
        print(json.dumps(result, indent=2))
