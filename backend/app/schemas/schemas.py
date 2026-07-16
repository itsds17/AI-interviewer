from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime

# ─── Auth ───────────────────────────────────────────────────────────────
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    role: Optional[str] = "candidate"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    created_at: datetime
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut

# ─── Resume ─────────────────────────────────────────────────────────────
class ParsedResume(BaseModel):
    name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    skills: List[str] = []
    education: List[Dict[str, Any]] = []
    experience: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    summary: Optional[str]

class ResumeOut(BaseModel):
    id: int
    filename: str
    parsed_data: Optional[ParsedResume]
    created_at: datetime
    class Config:
        from_attributes = True

# ─── Interview ───────────────────────────────────────────────────────────
class InterviewCreate(BaseModel):
    job_role: str
    job_description: Optional[str] = None
    interview_type: Optional[str] = "mixed"
    resume_id: Optional[int] = None

class QuestionOut(BaseModel):
    id: int
    question_text: str
    question_type: str
    skill_tested: Optional[str]
    order_index: int
    is_followup: bool
    class Config:
        from_attributes = True

class AnswerSubmit(BaseModel):
    question_id: int
    transcript: str
    duration_seconds: Optional[float] = None

class AnswerOut(BaseModel):
    id: int
    transcript: str
    technical_score: Optional[float]
    communication_score: Optional[float]
    confidence_score: Optional[float]
    ai_feedback: Optional[str]
    class Config:
        from_attributes = True

class InterviewOut(BaseModel):
    id: int
    job_role: str
    status: str
    interview_type: str
    questions: Optional[List[Any]] = []
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    created_at: datetime
    class Config:
        from_attributes = True

class FollowUpRequest(BaseModel):
    interview_id: int
    question_id: int
    answer_transcript: str

class ProctoringFlag(BaseModel):
    interview_id: int
    event_type: str  # look_away | multiple_faces | no_face | reading_screen
    timestamp: str
    severity: str  # low | medium | high

# ─── Report ──────────────────────────────────────────────────────────────
class ReportOut(BaseModel):
    id: int
    interview_id: int
    technical_score: float
    communication_score: float
    confidence_score: float
    problem_solving_score: float
    overall_score: float
    recommendation: str
    strengths: List[str]
    weaknesses: List[str]
    detailed_feedback: str
    skill_scores: Dict[str, float]
    generated_at: datetime
    class Config:
        from_attributes = True
