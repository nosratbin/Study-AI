---
paths:
  - "backend/app/services/{llm,rag,tutor,intelligence,ai_usage}.py"
  - "backend/app/api/routes/{ai,careers,coach,intelligence,projects}.py"
  - "backend/app/models/knowledge.py"
  - "backend/app/evals/**/*"
  - "backend/tests/fakes.py"
  - "backend/tests/test_{ai,llm,llm_chain,student_pro,tutor_eval}.py"
  - "web/src/app/**/{coach,interview,tutor}/**/*"
  - "web/src/components/learning/practice-quiz.tsx"
  - "mobile/src/app/**/{tutor,tutor-history,practice-quiz}.tsx"
  - "mobile/src/components/tutor/**/*"
---

# AI

- **AI**: `app/services/llm.py`. Chat runs through `ChainProvider`: Groq models (`GROQ_MODELS`, OpenAI-style API, each model has its own free quota of 30 req / 8k tokens a minute) -> Gemini (`GEMINI_MODEL` + `GEMINI_FALLBACK_MODELS`) -> Z.ai (`ZAI_MODELS`, GLM Flash). Providers without a key are skipped; any error or timeout hands over to the next. Embeddings always use Gemini. Tests override `get_llm` with `tests/fakes.py:FakeLLM`; `tests/test_llm_chain.py` covers the chain with `httpx.MockTransport`, `rag.py` (chunk, embed, pgvector cosine retrieve), `tutor.py` (prompts). Tutor quizzes are practice-only, never stored. Deleting a chat erases its text and sets `deleted_at` but keeps the rows, which the daily limit and AI costs count.
- **Daily caps**: tutor messages are counted from their rows; a call that stores nothing goes through `check_pace` + `count_use(db, user, kind)` (`services/ai_usage.py`, table `ai_daily_uses`, kinds in `DAILY`). Don't use the in-memory `limiter` for anything longer than a few minutes: Vercel restarts empty it.
- **Commit before calling a model** (`db.commit()` right before `llm.generate` or `llm.embed`): an open transaction holds one of the database's few connections for as long as the answer takes. `FakeLLM` fails the test otherwise.
