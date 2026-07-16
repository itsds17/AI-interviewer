# 🤖 AI Interviewer — Agentic AI Hiring Platform

An end-to-end AI-powered interview system using **LangChain + LangGraph** agentic pipelines that parses resumes, ingests job descriptions, generates dynamic interview questions, conducts voice interviews via OpenAI Whisper, evaluates answers in real time, and produces detailed hiring reports with Hire/No-Hire recommendations.

---

## ✨ Features

| Module | Description |
|---|---|
| **Resume Parser Agent** | Upload PDF/DOCX → LangChain chain extracts structured JSON (name, skills, experience, projects) |
| **JD Upload** | Upload Job Description as PDF/DOCX/TXT or paste text — used alongside resume to ground question generation |
| **Question Generator Agent** | LangGraph 4-node pipeline generates 10 personalised questions from Resume + JD |
| **Follow-up Agent** | LangChain chain generates context-aware follow-up based on each answer + conversation history |
| **Voice Engine** | Browser MediaRecorder → OpenAI Whisper → transcript → LangGraph evaluation |
| **Text Mode** | Type answers directly — same LangGraph evaluation pipeline |
| **Evaluation Agent** | LangGraph EvalState pipeline scores Technical, Communication, Confidence per answer |
| **Final Report Agent** | LangGraph ReportState pipeline generates Hire/No-Hire with strengths, weaknesses, skill scores |
| **Proctoring** | Webcam monitoring (react-webcam) with look-away and tab-switch detection |
| **JWT Auth** | Secure login/register for candidates and recruiters |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        React Frontend                            │
│  Login → Upload Resume + JD → Setup → Interview → Report        │
└────────────────────────┬────────────────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────────────────┐
│                      FastAPI Backend                             │
│  /auth   /resume   /interview   /report                         │
├──────────────┬──────────────────┬──────────────────────────────┤
│  LangGraph   │    LangGraph     │       LangGraph               │
│  Question    │   Evaluation     │       Report                  │
│  Generator   │     Agent        │       Generator               │
│  (4 nodes)   │   (3 nodes)      │      (3 nodes)                │
├──────────────┴──────────────────┴──────────────────────────────┤
│              LangChain Chains + ChatPromptTemplates              │
│         (Resume Parser · Follow-up Agent · All Prompts)         │
├─────────────────────────────────────────────────────────────────┤
│                    GPT-4o   |   Whisper                          │
├─────────────────────────────────────────────────────────────────┤
│                      PostgreSQL                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🤖 Agentic AI Flow

```
Resume PDF/DOCX + Job Description (PDF/DOCX/paste)
         ↓
LangChain Resume Parser Chain
(ChatPromptTemplate | ChatOpenAI | JsonOutputParser | RunnableWithFallbacks)
         ↓
Structured JSON: { name, skills, experience, projects }
         ↓
LangGraph Question Generator Pipeline
  Node 1: build_context   → formats Resume + JD into prompt variables
  Node 2: generate_questions → GPT-4o generates 10 tailored questions
  Node 3: validate_output → cleans + validates JSON structure
  Node 4: fallback (conditional) → hardcoded questions if AI fails
         ↓
Interview Starts — Webcam Proctoring Active
         ↓
Candidate Answers (Voice → Whisper → Text   OR   Direct Text)
         ↓
LangGraph Evaluation Pipeline (per answer)
  Node 1: evaluate → GPT-4o scores Technical + Communication + Confidence
  Node 2: validate → clamps scores to 0-10
         ↓
LangChain Follow-up Chain
  ChatPromptTemplate | ChatOpenAI → one probing follow-up question
         ↓
Interview Ends
         ↓
LangGraph Report Pipeline
  Node 1: build_context  → formats full Q&A transcript + proctoring events
  Node 2: generate_report → GPT-4o writes holistic hiring report
  Node 3: validate_report → enforces score bounds + recommendation enum
         ↓
Final Report: Overall Score · Recommendation · Skill Breakdown · Strengths · Weaknesses
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 14+
- OpenAI API key

### 1. Clone & Configure

```bash
git clone https://github.com/yourusername/ai-interviewer.git
cd ai-interviewer
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env — add OPENAI_API_KEY and DATABASE_URL
createdb ai_interviewer
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

App → **http://localhost:3000** | API Docs → **http://localhost:8000/docs**

### 4. Docker (recommended)

```bash
cp backend/.env.example .env
# Add OPENAI_API_KEY to .env
docker-compose up --build
```

---

## 🔑 Environment Variables

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/ai_interviewer
OPENAI_API_KEY=sk-...
SECRET_KEY=your-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

---

## 📁 Project Structure

```
ai-interviewer/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── prompts.py          # All 5 ChatPromptTemplates (prompt engineering)
│   │   │   ├── question_agent.py   # LangGraph QuestionGenState pipeline (4 nodes)
│   │   │   └── evaluation_agent.py # LangGraph EvalState + ReportState pipelines
│   │   ├── services/
│   │   │   ├── resume_parser.py    # LangChain chain: PDF/DOCX → GPT-4o → JSON
│   │   │   └── speech_service.py   # OpenAI Whisper STT
│   │   ├── api/
│   │   │   ├── auth.py             # JWT register/login
│   │   │   ├── resume.py           # Upload + parse
│   │   │   ├── interview.py        # Full interview flow
│   │   │   └── report.py           # Report generation
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── security.py
│   │   ├── models/user.py          # SQLAlchemy ORM
│   │   ├── schemas/schemas.py      # Pydantic v2
│   │   └── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── InterviewPage.tsx   # Voice + text + webcam proctoring
│       │   ├── ReportPage.tsx      # Charts + recommendation
│       │   └── ...
│       ├── store/authStore.ts      # Zustand + persist
│       └── utils/api.ts
├── docker-compose.yml
└── docs/
    └── RESUME_BULLETS.md
```

---

## 🔌 API Reference

### Auth
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Get JWT token |

### Resume
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/resume/upload` | Upload PDF/DOCX → LangChain parse |
| GET | `/api/resume/my-resumes` | List all resumes |

### Interview
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/interview/create` | Create session + LangGraph question generation (JD as text) |
| POST | `/api/interview/create-with-jd` | Same but JD as uploaded file |
| POST | `/api/interview/{id}/start` | Begin interview |
| GET | `/api/interview/{id}/questions` | Fetch questions |
| POST | `/api/interview/{id}/submit-text-answer` | Submit text → LangGraph evaluate |
| POST | `/api/interview/{id}/submit-voice-answer` | Upload audio → Whisper → LangGraph evaluate |
| POST | `/api/interview/generate-followup` | LangChain follow-up chain |
| POST | `/api/interview/{id}/end` | End interview |
| POST | `/api/interview/{id}/proctoring-flag` | Log webcam event |

### Report
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/report/{id}/generate` | LangGraph report pipeline |
| GET | `/api/report/{id}` | Fetch report |

---

## 🔧 Tech Stack

| Layer | Technology | Why |
|---|---|---|
| **Agentic AI** | LangGraph | Stateful multi-node agent pipelines with conditional edges and typed state |
| **LLM Framework** | LangChain | Prompt templates, chains, output parsers, fallbacks |
| **LLM** | OpenAI GPT-4o | Best structured JSON output reliability for agentic workflows |
| **Speech-to-Text** | OpenAI Whisper | Best accuracy for technical terms and varied accents |
| **Prompt Engineering** | ChatPromptTemplate | Centralised prompts with roles, rubrics, CoT, few-shot examples |
| **Backend** | FastAPI | Async Python API — critical for concurrent LangChain `ainvoke` calls |
| **ORM** | SQLAlchemy + Alembic | Mature Python ORM + database migrations |
| **Database** | PostgreSQL | Relational integrity for interview/question/answer relationships |
| **Auth** | JWT + bcrypt | Stateless authentication, secure password hashing |
| **File Parsing** | pdfplumber + python-docx | PDF and DOCX text extraction for resumes and JDs |
| **Frontend** | React 18 + TypeScript | Type-safe component-based UI |
| **Styling** | Tailwind CSS | Utility-first dark-theme styling |
| **State** | Zustand | Lightweight global state for auth |
| **Charts** | Recharts | Radar + Bar charts for report visualisation |
| **Voice** | MediaRecorder API | In-browser audio recording |
| **Webcam** | react-webcam | Proctoring camera feed |
| **Container** | Docker + Docker Compose | One-command deployment |
| **Web Server** | Nginx | Serves React SPA + proxies API |

---

## 🧠 Prompt Engineering Techniques Used

| Prompt | Techniques Applied |
|---|---|
| Resume Parser | Role assignment, strict JSON schema, negative instructions (no hallucination, no markdown) |
| Question Generator | Senior interviewer persona, difficulty ladder, few-shot example, CoT (3-step think-before-generate) |
| Follow-up Agent | Dynamic context injection, 5 follow-up strategies (A–E), conversation history window |
| Evaluation Agent | Rubric-based scoring (0-10 per dimension), CoT (ideal answer → gap analysis → score) |
| Report Generator | VP-level persona, evidence-based writing, recommendation thresholds with exact cutoffs |

---

## 🔮 Roadmap

- [ ] MediaPipe FaceMesh — real gaze tracking per video frame
- [ ] Streaming tokens — real-time GPT-4o token streaming to frontend
- [ ] LangSmith tracing — observe and debug every LangGraph node execution
- [ ] Vector DB (Pinecone) — semantic search over question banks
- [ ] Gemini integration — swap GPT-4o for Gemini via LangChain's provider abstraction
- [ ] PDF report export — downloadable hiring report
- [ ] Recruiter dashboard — compare candidates side by side

---

## 📄 License

MIT License.
