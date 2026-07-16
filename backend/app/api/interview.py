import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, Resume, Interview, Question, Answer, Report, InterviewStatus
from app.schemas.schemas import (
    InterviewCreate, InterviewOut, QuestionOut, AnswerSubmit,
    AnswerOut, FollowUpRequest, ProctoringFlag
)
from app.agents.question_agent import generate_interview_questions, generate_followup_question, get_fallback_questions
from app.agents.evaluation_agent import evaluate_answer, get_fallback_scores
from app.services.speech_service import transcribe_audio, save_audio, clean_transcript
from app.core.config import settings

router = APIRouter()


@router.post("/create-with-jd", response_model=InterviewOut)
async def create_interview_with_jd_file(
    job_role: str = Form(...),
    interview_type: str = Form("mixed"),
    resume_id: Optional[int] = Form(None),
    jd_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create interview where the JD is uploaded as a PDF / DOCX / TXT file."""
    from app.services.resume_parser import extract_text_from_pdf, extract_text_from_docx
    from pathlib import Path

    jd_bytes = await jd_file.read()
    ext = Path(jd_file.filename).suffix.lower()
    if ext == ".pdf":
        job_description = extract_text_from_pdf(jd_bytes)
    elif ext in [".docx", ".doc"]:
        job_description = extract_text_from_docx(jd_bytes)
    else:
        job_description = jd_bytes.decode("utf-8", errors="ignore")

    parsed_resume = {"name": current_user.full_name, "skills": [], "experience": [], "projects": []}
    if resume_id:
        resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
        if resume and resume.parsed_data:
            parsed_resume = resume.parsed_data

    try:
        questions_data = await generate_interview_questions(
            parsed_resume=parsed_resume,
            job_role=job_role,
            job_description=job_description,
            interview_type=interview_type,
            num_questions=10,
        )
    except Exception as e:
        print(f"AI question generation failed: {e}")
        questions_data = get_fallback_questions(job_role)

    interview = Interview(
        candidate_id=current_user.id,
        resume_id=resume_id,
        job_role=job_role,
        job_description=job_description[:4000],
        interview_type=interview_type,
        status=InterviewStatus.PENDING,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)

    for q_data in questions_data:
        question = Question(
            interview_id=interview.id,
            question_text=q_data["question_text"],
            question_type=q_data.get("question_type", "general"),
            skill_tested=q_data.get("skill_tested"),
            order_index=q_data.get("order_index", 0),
            is_followup=False,
        )
        db.add(question)
    db.commit()
    return interview


@router.post("/create", response_model=InterviewOut)
async def create_interview(
    data: InterviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new interview session and generate questions."""
    # Get resume if provided
    parsed_resume = {"name": current_user.full_name, "skills": [], "experience": [], "projects": []}
    if data.resume_id:
        resume = db.query(Resume).filter(Resume.id == data.resume_id, Resume.user_id == current_user.id).first()
        if resume and resume.parsed_data:
            parsed_resume = resume.parsed_data

    # Generate questions
    try:
        questions_data = await generate_interview_questions(
            parsed_resume=parsed_resume,
            job_role=data.job_role,
            job_description=data.job_description,
            interview_type=data.interview_type,
            num_questions=10,
        )
    except Exception as e:
        print(f"AI question generation failed: {e}")
        questions_data = get_fallback_questions(data.job_role)

    # Create interview
    interview = Interview(
        candidate_id=current_user.id,
        resume_id=data.resume_id,
        job_role=data.job_role,
        job_description=data.job_description,
        interview_type=data.interview_type,
        status=InterviewStatus.PENDING,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)

    # Save questions
    for q_data in questions_data:
        question = Question(
            interview_id=interview.id,
            question_text=q_data["question_text"],
            question_type=q_data.get("question_type", "general"),
            skill_tested=q_data.get("skill_tested"),
            order_index=q_data.get("order_index", 0),
            is_followup=False,
        )
        db.add(question)
    db.commit()

    return interview


@router.post("/{interview_id}/start")
def start_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.candidate_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    interview.status = InterviewStatus.IN_PROGRESS
    interview.started_at = datetime.utcnow()
    db.commit()
    return {"message": "Interview started", "interview_id": interview_id}


@router.get("/{interview_id}/questions", response_model=list[QuestionOut])
def get_questions(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.candidate_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    questions = db.query(Question).filter(
        Question.interview_id == interview_id
    ).order_by(Question.order_index).all()
    return questions


@router.post("/{interview_id}/submit-text-answer", response_model=AnswerOut)
async def submit_text_answer(
    interview_id: int,
    answer_data: AnswerSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit a text-based answer and evaluate it."""
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.candidate_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    question = db.query(Question).filter(Question.id == answer_data.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Evaluate answer
    try:
        eval_result = await evaluate_answer(
            question=question.question_text,
            answer=answer_data.transcript,
            skill_tested=question.skill_tested or "general",
            question_type=question.question_type,
        )
    except Exception as e:
        print(f"Evaluation failed: {e}")
        eval_result = get_fallback_scores(answer_data.transcript)

    # Save answer
    answer = Answer(
        interview_id=interview_id,
        question_id=answer_data.question_id,
        transcript=answer_data.transcript,
        duration_seconds=answer_data.duration_seconds,
        technical_score=eval_result.get("technical_score"),
        communication_score=eval_result.get("communication_score"),
        confidence_score=eval_result.get("confidence_score"),
        ai_feedback=eval_result.get("feedback"),
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return answer


@router.post("/{interview_id}/submit-voice-answer", response_model=AnswerOut)
async def submit_voice_answer(
    interview_id: int,
    question_id: int = Form(...),
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload audio, transcribe with Whisper, then evaluate."""
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.candidate_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Read audio
    audio_bytes = await audio.read()
    audio_filename = f"{uuid.uuid4()}_{audio.filename}"

    # Transcribe
    try:
        transcript_result = await transcribe_audio(audio_bytes, audio.filename)
        transcript = clean_transcript(transcript_result["text"])
        duration = transcript_result.get("duration")
    except Exception as e:
        print(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Audio transcription failed: {str(e)}")

    # Save audio file
    audio_path = await save_audio(audio_bytes, audio_filename)

    # Evaluate
    try:
        eval_result = await evaluate_answer(
            question=question.question_text,
            answer=transcript,
            skill_tested=question.skill_tested or "general",
            question_type=question.question_type,
        )
    except Exception as e:
        eval_result = get_fallback_scores(transcript)

    # Save answer
    answer = Answer(
        interview_id=interview_id,
        question_id=question_id,
        transcript=transcript,
        audio_path=audio_path,
        duration_seconds=duration,
        technical_score=eval_result.get("technical_score"),
        communication_score=eval_result.get("communication_score"),
        confidence_score=eval_result.get("confidence_score"),
        ai_feedback=eval_result.get("feedback"),
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return answer


@router.post("/generate-followup")
async def generate_followup(
    data: FollowUpRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a dynamic follow-up question. Max 2 per question, then auto-advance."""
    question = db.query(Question).filter(Question.id == data.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Count existing follow-ups for this specific question
    existing_followups = db.query(Question).filter(
        Question.parent_question_id == data.question_id,
        Question.is_followup == True,
        Question.interview_id == data.interview_id,
    ).count()

    # If 2 follow-ups already asked → tell frontend to move to next question
    if existing_followups >= 2:
        return {
            "question_id": None,
            "question_text": None,
            "auto_advance": True,          # ← frontend reads this
            "message": "Maximum follow-ups reached. Moving to next question."
        }

    # Get conversation history for this interview
    answers = db.query(Answer).filter(Answer.interview_id == data.interview_id).all()
    history = []
    for ans in answers[-3:]:
        q = db.query(Question).filter(Question.id == ans.question_id).first()
        if q:
            history.append({"question": q.question_text, "answer": ans.transcript})

    try:
        followup_text = await generate_followup_question(
            original_question=question.question_text,
            candidate_answer=data.answer_transcript,
            skill_being_tested=question.skill_tested or "general",
            conversation_history=history,
        )
    except Exception as e:
        followup_text = "Can you elaborate more on that point?"

    # Save as new question
    followup_q = Question(
        interview_id=data.interview_id,
        question_text=followup_text,
        question_type="followup",
        skill_tested=question.skill_tested,
        order_index=999,
        is_followup=True,
        parent_question_id=data.question_id,
    )
    db.add(followup_q)
    db.commit()
    db.refresh(followup_q)

    return {
        "question_id": followup_q.id,
        "question_text": followup_text,
        "auto_advance": False,
        "followups_used": existing_followups + 1,   # 1 or 2
        "followups_remaining": 2 - (existing_followups + 1),  # 1 or 0
    }


@router.post("/{interview_id}/end")
def end_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.candidate_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    interview.status = InterviewStatus.COMPLETED
    interview.ended_at = datetime.utcnow()
    db.commit()
    return {"message": "Interview ended", "interview_id": interview_id}


@router.post("/{interview_id}/proctoring-flag")
def add_proctoring_flag(
    interview_id: int,
    flag: ProctoringFlag,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.candidate_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    flags = interview.proctoring_flags or []
    flags.append({
        "event_type": flag.event_type,
        "timestamp": flag.timestamp,
        "severity": flag.severity,
    })
    interview.proctoring_flags = flags
    db.commit()
    return {"message": "Flag recorded"}


@router.get("/my-interviews", response_model=list[InterviewOut])
def get_my_interviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Interview).filter(Interview.candidate_id == current_user.id).order_by(Interview.created_at.desc()).all()
