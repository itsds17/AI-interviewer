from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, Interview, Question, Answer, Report, InterviewStatus
from app.schemas.schemas import ReportOut
from app.agents.evaluation_agent import generate_final_report

router = APIRouter()


@router.post("/{interview_id}/generate", response_model=ReportOut)
async def generate_report(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate final evaluation report for completed interview."""
    interview = db.query(Interview).filter(
        Interview.id == interview_id,
        Interview.candidate_id == current_user.id
    ).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    if interview.status != InterviewStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Interview must be completed first")

    # Check if report exists
    existing = db.query(Report).filter(Report.interview_id == interview_id).first()
    if existing:
        return existing

    # Get all Q&A
    questions = db.query(Question).filter(Question.interview_id == interview_id).all()
    answers = db.query(Answer).filter(Answer.interview_id == interview_id).all()

    answer_map = {a.question_id: a for a in answers}
    qa_list = []
    for q in questions:
        ans = answer_map.get(q.id)
        qa_list.append({
            "question": q.question_text,
            "question_type": q.question_type,
            "skill_tested": q.skill_tested,
            "answer": ans.transcript if ans else "No answer provided",
            "technical_score": ans.technical_score if ans else 0,
            "communication_score": ans.communication_score if ans else 0,
            "confidence_score": ans.confidence_score if ans else 0,
        })

    # Get parsed resume
    parsed_resume = {"name": current_user.full_name, "skills": []}
    if interview.resume and interview.resume.parsed_data:
        parsed_resume = interview.resume.parsed_data

    try:
        report_data = await generate_final_report(
            job_role=interview.job_role,
            parsed_resume=parsed_resume,
            questions_and_answers=qa_list,
            proctoring_flags=interview.proctoring_flags or [],
        )
    except Exception as e:
        print(f"Report generation failed: {e}")
        # Compute averages from individual scores
        tech_scores = [a.technical_score for a in answers if a.technical_score]
        comm_scores = [a.communication_score for a in answers if a.communication_score]
        conf_scores = [a.confidence_score for a in answers if a.confidence_score]

        avg = lambda lst: round(sum(lst) / len(lst), 1) if lst else 5.0
        overall = avg(tech_scores + comm_scores + conf_scores)

        report_data = {
            "technical_score": avg(tech_scores),
            "communication_score": avg(comm_scores),
            "confidence_score": avg(conf_scores),
            "problem_solving_score": avg(tech_scores),
            "overall_score": overall,
            "recommendation": "Hire" if overall >= 7 else "Maybe" if overall >= 5 else "No Hire",
            "strengths": ["Completed the interview"],
            "weaknesses": ["Could not generate detailed analysis"],
            "detailed_feedback": "AI report generation encountered an error. Scores are computed from individual question evaluations.",
            "skill_scores": {},
        }

    report = Report(
        interview_id=interview_id,
        technical_score=report_data.get("technical_score", 5.0),
        communication_score=report_data.get("communication_score", 5.0),
        confidence_score=report_data.get("confidence_score", 5.0),
        problem_solving_score=report_data.get("problem_solving_score", 5.0),
        overall_score=report_data.get("overall_score", 5.0),
        recommendation=report_data.get("recommendation", "Maybe"),
        strengths=report_data.get("strengths", []),
        weaknesses=report_data.get("weaknesses", []),
        detailed_feedback=report_data.get("detailed_feedback", ""),
        skill_scores=report_data.get("skill_scores", {}),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("/{interview_id}", response_model=ReportOut)
def get_report(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interview = db.query(Interview).filter(
        Interview.id == interview_id,
        Interview.candidate_id == current_user.id
    ).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    report = db.query(Report).filter(Report.interview_id == interview_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not yet generated")
    return report
