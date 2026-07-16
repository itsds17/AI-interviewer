from sqlalchemy import Column, Integer, String, DateTime, JSON, Float, ForeignKey, Text, Boolean, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum

class InterviewStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    role = Column(String, default="candidate")  # candidate | recruiter | admin
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    interviews = relationship("Interview", back_populates="candidate")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    parsed_data = Column(JSON)  # name, skills, education, experience, projects
    raw_text = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User")
    interviews = relationship("Interview", back_populates="resume")


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True)
    job_role = Column(String, nullable=False)
    job_description = Column(Text, nullable=True)
    status = Column(Enum(InterviewStatus), default=InterviewStatus.PENDING)
    interview_type = Column(String, default="technical")  # technical | hr | mixed
    questions = Column(JSON, default=[])  # list of question objects
    answers = Column(JSON, default=[])    # list of answer objects
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    proctoring_flags = Column(JSON, default=[])  # eye tracking events

    candidate = relationship("User", back_populates="interviews")
    resume = relationship("Resume", back_populates="interviews")
    report = relationship("Report", back_populates="interview", uselist=False)


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    question_type = Column(String)  # technical | behavioral | followup
    skill_tested = Column(String, nullable=True)
    order_index = Column(Integer, default=0)
    is_followup = Column(Boolean, default=False)
    parent_question_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    interview = relationship("Interview")


class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    transcript = Column(Text, nullable=False)
    audio_path = Column(String, nullable=True)
    duration_seconds = Column(Float, nullable=True)
    technical_score = Column(Float, nullable=True)
    communication_score = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)
    ai_feedback = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    interview = relationship("Interview")
    question = relationship("Question")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"), unique=True, nullable=False)
    technical_score = Column(Float)
    communication_score = Column(Float)
    confidence_score = Column(Float)
    problem_solving_score = Column(Float)
    overall_score = Column(Float)
    recommendation = Column(String)  # Strong Hire | Hire | Maybe | No Hire
    strengths = Column(JSON, default=[])
    weaknesses = Column(JSON, default=[])
    detailed_feedback = Column(Text)
    skill_scores = Column(JSON, default={})  # per-skill breakdown
    generated_at = Column(DateTime(timezone=True), server_default=func.now())

    interview = relationship("Interview", back_populates="report")
