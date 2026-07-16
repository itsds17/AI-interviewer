# 📄 Resume Section — AI Interviewer Project

---

## Projects

### AI Interviewer — Agentic AI Hiring System
**Tech Stack:** LangGraph · LangChain · GPT-4o · OpenAI Whisper · RAG · ChromaDB · Fine-tuning · Prompt Engineering · FastAPI · React · TypeScript · PostgreSQL · Docker

- Architected a **4-node LangGraph agentic pipeline** with typed `QuestionGenState` and conditional edges — nodes `build_context → retrieve_questions → generate → validate` — enabling stateful, self-recovering AI interview orchestration with automatic fallback routing
- Built a **RAG-powered question generation system** using ChromaDB as a local vector store seeded with 300+ expert interview questions; on each session, semantic search retrieves the top-5 most relevant questions based on candidate skills + JD embeddings, which are injected into the LangChain `ChatPromptTemplate` to ground GPT-4o's output in real interviewer expertise
- Implemented **OpenAI fine-tuning pipeline** on `gpt-4o-mini` for the evaluation agent — built a JSONL dataset builder combining curated seed examples with GPT-4o-generated synthetic data, reducing evaluation prompt length by 60% while achieving more consistent rubric-calibrated scoring across Technical, Communication, and Confidence dimensions
- Engineered **5 production-grade prompt templates** using LangChain `ChatPromptTemplate` with role assignment, rubric-based scoring, chain-of-thought directives, difficulty ladder instructions, and strict JSON output constraints — fine-tuned model uses a shortened 2-line system prompt vs the original 40-line rubric, demonstrating the practical difference between prompt engineering and fine-tuning
- Developed a **voice-to-evaluation pipeline**: browser `MediaRecorder` captures audio → OpenAI Whisper API transcribes → LangGraph `EvalState` pipeline (3 nodes) scores Technical, Communication, Confidence — end-to-end multimodal candidate assessment with `RunnableWithFallbacks` for zero-downtime resilience
- Built a **dynamic Follow-up Agent** using LangChain chain with a 3-turn sliding window context buffer — injects recent Q&A history into GPT-4o to generate probing follow-ups that reference what the candidate actually said, replicating adaptive senior interviewer behaviour
- Produced **LLM-generated hiring reports** (Strong Hire / Hire / Maybe / No Hire) via a LangGraph `ReportState` pipeline with per-skill score breakdowns, proctoring event integration, strengths/weaknesses, and visualised with Recharts Radar and Bar charts in React

---

## One-liner (for AI Engineer summary section)
Built a multi-agent AI interview system using LangGraph + LangChain + RAG (ChromaDB) + GPT-4o fine-tuning that parses resumes, retrieves expert questions semantically, evaluates voice answers with a calibrated fine-tuned model, and generates automated Hire/No-Hire reports.

---

## Keywords for Skills section
`LangChain` · `LangGraph` · `Agentic AI` · `RAG` · `ChromaDB` · `Fine-tuning` · `GPT-4o` · `OpenAI Whisper` · `Prompt Engineering` · `Structured Outputs` · `Vector Search` · `Multi-Agent Systems` · `FastAPI` · `React` · `PostgreSQL` · `Docker`
