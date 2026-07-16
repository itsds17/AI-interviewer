"""
Expert question bank used to seed ChromaDB vector store.
These questions were curated from real technical interviews at top AI companies.
RAG retrieves the most relevant ones based on candidate skills + JD.
"""

QUESTION_BANK = [
    # ── LLM / GPT / Foundation Models ──────────────────────────────────────
    {"question": "Explain the transformer architecture — what is the role of self-attention and why did it replace RNNs?", "skill": "LLM", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "What is the difference between GPT-style (decoder-only) and BERT-style (encoder-only) transformers? When would you use each?", "skill": "LLM", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "Explain KV caching in transformer inference. How does it speed up generation and what are its memory tradeoffs?", "skill": "LLM", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "What is temperature, top-p, and top-k sampling in LLM decoding? How would you tune them for a production interview evaluation system?", "skill": "LLM", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "How does RLHF (Reinforcement Learning from Human Feedback) work, and what problems does it solve that supervised fine-tuning alone cannot?", "skill": "LLM", "type": "technical", "difficulty": "hard", "role": "ML Engineer"},
    {"question": "What is context window and how does long-context handling (like RoPE scaling) work in modern LLMs?", "skill": "LLM", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "Compare GPT-4o, Claude, and Gemini. When would you choose one over the other for a production agentic system?", "skill": "LLM", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "What are hallucinations in LLMs? What techniques do you use to detect and reduce them in production?", "skill": "LLM", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "Explain the difference between zero-shot, few-shot, and chain-of-thought prompting with examples.", "skill": "LLM", "type": "technical", "difficulty": "easy", "role": "AI Engineer"},
    {"question": "What is speculative decoding and how does it improve LLM inference latency?", "skill": "LLM", "type": "technical", "difficulty": "hard", "role": "ML Engineer"},

    # ── Prompt Engineering ───────────────────────────────────────────────────
    {"question": "Walk me through how you would design a prompt to reliably produce structured JSON output from an LLM without it adding markdown fences or extra text.", "skill": "Prompt Engineering", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "What is chain-of-thought prompting and when does it help? Give a concrete example from a project you built.", "skill": "Prompt Engineering", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "How do you build a prompt evaluation framework? What metrics would you track to know if your prompts are degrading over time?", "skill": "Prompt Engineering", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "Explain the difference between system prompt, user prompt, and assistant prefill. How do you use each strategically?", "skill": "Prompt Engineering", "type": "technical", "difficulty": "easy", "role": "AI Engineer"},
    {"question": "What is prompt injection and how do you defend against it in a production AI system that accepts user input?", "skill": "Prompt Engineering", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "How would you reduce prompt token cost by 50% in a system that makes 10,000 LLM calls per day without losing output quality?", "skill": "Prompt Engineering", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "What is the ReAct prompting pattern and how does it differ from standard chain-of-thought?", "skill": "Prompt Engineering", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},

    # ── RAG ──────────────────────────────────────────────────────────────────
    {"question": "Explain the full RAG pipeline from document ingestion to answer generation. What are the failure points at each stage?", "skill": "RAG", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "What chunking strategy would you use for a RAG system over legal documents vs a RAG system over code? Why?", "skill": "RAG", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "Compare dense retrieval (embeddings + cosine similarity) vs sparse retrieval (BM25). When would you use hybrid search?", "skill": "RAG", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "What is a re-ranker in RAG and why is it necessary even when you already have good embeddings?", "skill": "RAG", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "How do you evaluate RAG system quality? What metrics do you use — faithfulness, relevance, groundedness?", "skill": "RAG", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "What is the lost-in-the-middle problem in RAG and how do you mitigate it?", "skill": "RAG", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "How would you handle multi-hop reasoning in RAG — where answering one question requires combining information from multiple documents?", "skill": "RAG", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "What embedding models would you compare for a production RAG system? How do you choose between OpenAI, Cohere, and open-source models?", "skill": "RAG", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},

    # ── LangChain / LangGraph ────────────────────────────────────────────────
    {"question": "What is LangChain and what problem does it solve compared to calling OpenAI API directly?", "skill": "LangChain", "type": "technical", "difficulty": "easy", "role": "AI Engineer"},
    {"question": "Explain the LangChain LCEL (LangChain Expression Language) pipe operator. How does it differ from the older chain classes?", "skill": "LangChain", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "What is LangGraph and how is it different from LangChain's Sequential Chain? When would you use a graph instead of a chain?", "skill": "LangGraph", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "How do you implement conditional routing in LangGraph? Give an example of when a node's output determines which node runs next.", "skill": "LangGraph", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "What is LangSmith and why is observability critical for production LLM applications?", "skill": "LangChain", "type": "technical", "difficulty": "easy", "role": "AI Engineer"},
    {"question": "How do you handle LLM output parsing failures in a LangChain pipeline at scale? Walk me through your error handling strategy.", "skill": "LangChain", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "Explain the RunnableWithFallbacks pattern in LangChain. When would you use it vs a try-except block?", "skill": "LangChain", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},

    # ── Fine-tuning ───────────────────────────────────────────────────────────
    {"question": "When would you fine-tune an LLM vs use prompt engineering? What signals tell you that fine-tuning is the right choice?", "skill": "Fine-tuning", "type": "technical", "difficulty": "medium", "role": "ML Engineer"},
    {"question": "Explain LoRA (Low-Rank Adaptation). How does it reduce the memory cost of fine-tuning a large model?", "skill": "Fine-tuning", "type": "technical", "difficulty": "hard", "role": "ML Engineer"},
    {"question": "What is catastrophic forgetting in fine-tuning and how do you mitigate it?", "skill": "Fine-tuning", "type": "technical", "difficulty": "hard", "role": "ML Engineer"},
    {"question": "How would you build a fine-tuning dataset for an interview evaluation model? What format does OpenAI expect?", "skill": "Fine-tuning", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "What is QLoRA and how does it differ from LoRA? What hardware can you fine-tune a 7B model on with QLoRA?", "skill": "Fine-tuning", "type": "technical", "difficulty": "hard", "role": "ML Engineer"},
    {"question": "How do you prevent overfitting when fine-tuning on a small dataset of 500-1000 examples?", "skill": "Fine-tuning", "type": "technical", "difficulty": "medium", "role": "ML Engineer"},

    # ── Python / FastAPI ──────────────────────────────────────────────────────
    {"question": "Explain async/await in Python. Why is it critical when building an API that makes multiple LLM calls?", "skill": "FastAPI", "type": "technical", "difficulty": "medium", "role": "Backend Engineer"},
    {"question": "How does dependency injection work in FastAPI? Explain yield dependencies and why they matter for database connection management.", "skill": "FastAPI", "type": "technical", "difficulty": "medium", "role": "Backend Engineer"},
    {"question": "What is Pydantic v2 and how does it differ from v1? Why does FastAPI use it for request/response validation?", "skill": "FastAPI", "type": "technical", "difficulty": "easy", "role": "Backend Engineer"},
    {"question": "How would you rate-limit an API endpoint that calls GPT-4o to prevent cost overruns and abuse?", "skill": "FastAPI", "type": "technical", "difficulty": "hard", "role": "Backend Engineer"},
    {"question": "Explain SQLAlchemy's session lifecycle. What happens if you don't close a session and why does it matter under load?", "skill": "FastAPI", "type": "technical", "difficulty": "medium", "role": "Backend Engineer"},

    # ── Machine Learning ──────────────────────────────────────────────────────
    {"question": "Explain the bias-variance tradeoff. How does it apply to choosing between a fine-tuned small model vs prompting a large model?", "skill": "Machine Learning", "type": "technical", "difficulty": "medium", "role": "ML Engineer"},
    {"question": "What evaluation metrics would you use for a text classification model vs a generative model? Why are they different?", "skill": "Machine Learning", "type": "technical", "difficulty": "medium", "role": "ML Engineer"},
    {"question": "What is BLEU score and why is it a poor metric for evaluating LLM outputs in open-ended generation tasks?", "skill": "Machine Learning", "type": "technical", "difficulty": "medium", "role": "ML Engineer"},
    {"question": "How do you detect and handle data drift in a production ML model that is scoring candidate interview answers?", "skill": "Machine Learning", "type": "technical", "difficulty": "hard", "role": "ML Engineer"},

    # ── System Design ─────────────────────────────────────────────────────────
    {"question": "Design an AI interview system that needs to handle 10,000 concurrent interviews. Walk me through your architecture.", "skill": "System Design", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "How would you design a caching layer for LLM responses in an interview platform to reduce OpenAI API costs by 60%?", "skill": "System Design", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},
    {"question": "How would you make your LangGraph pipeline observable in production — what would you log, trace, and alert on?", "skill": "System Design", "type": "technical", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "Design a feedback loop so that poor interview evaluations (flagged by recruiters) automatically improve your evaluation model over time.", "skill": "System Design", "type": "technical", "difficulty": "hard", "role": "AI Engineer"},

    # ── Behavioral ───────────────────────────────────────────────────────────
    {"question": "Tell me about yourself and what drew you to AI engineering specifically.", "skill": "Communication", "type": "behavioral", "difficulty": "easy", "role": "All"},
    {"question": "Describe the most technically challenging AI project you have built. What was the hardest problem and how did you solve it?", "skill": "Problem Solving", "type": "behavioral", "difficulty": "medium", "role": "All"},
    {"question": "Tell me about a time an LLM behaved unexpectedly in production. How did you debug and fix it?", "skill": "Debugging", "type": "behavioral", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "How do you stay updated with the fast-moving AI landscape? What sources do you follow and how do you decide what to learn?", "skill": "Learning", "type": "behavioral", "difficulty": "easy", "role": "All"},
    {"question": "Tell me about a time you had to make a build vs buy decision for an AI component. What framework did you use?", "skill": "Decision Making", "type": "behavioral", "difficulty": "medium", "role": "AI Engineer"},
    {"question": "Describe a situation where you disagreed with your team on an AI approach. How did you handle it?", "skill": "Collaboration", "type": "behavioral", "difficulty": "medium", "role": "All"},
    {"question": "Where do you see AI engineering in 3 years and how are you positioning yourself for that future?", "skill": "Vision", "type": "behavioral", "difficulty": "easy", "role": "All"},
    {"question": "What are the ethical concerns you consider when building AI systems that evaluate humans?", "skill": "AI Ethics", "type": "behavioral", "difficulty": "medium", "role": "AI Engineer"},
]
