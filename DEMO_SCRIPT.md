# 7-minute demo plan

| Time | Show | Say |
|---|---|---|
| 0:00-0:45 | README diagram | Problem, user (recruiter screening resumes), stack: FastAPI + pypdf + SQLite + one HTML page, all in Docker |
| 0:45-1:30 | Terminal: `docker compose up --build`, open localhost:8000 | One command launches everything; data persists in a volume |
| 1:30-3:00 | Upload `samples/jane_doe.pdf`, then the other two; click a tag (Python), type "acme" in search, delete one | Core features: upload, summary view, storage, tag filter, search |
| 3:00-5:30 | Windsurf: `main.py` (`parse`) → `llm.py` → `extractor.py` → `db.py` → `index.html` | Walk the request path; LLM first with rule fallback; explain each extraction rule; show how Cascade prompts produced each piece |
| 5:30-6:30 | `pytest -q`; mention the phone bug fixed (5-digit group "43210" was truncated) | What broke and how tests caught it |
| 6:30-7:00 | README "Limitations" | What could improve: OCR, normalising LLM skill names, SQL-side filtering |

## Suggested Windsurf (Cascade) prompts to build it step by step

1. "Create a FastAPI app with a POST /api/resumes endpoint that accepts a PDF upload and extracts text with pypdf."
2. "Write app/extractor.py that extracts name, email, phone, skills (from a vocabulary list) and work experience entries (title, date range, bullet details) from resume text using regex."
3. "Store results in SQLite with the extracted fields as a JSON column; add list, get and delete endpoints. The list endpoint filters by repeated ?skill= tags and a ?q= search."
4. "Build a single index.html with vanilla JS: drag-and-drop upload, a summary card, a saved-resume list, clickable skill tag filters and a search box."
5. "Add a Dockerfile and docker-compose.yml with a volume for the database."
6. "Write pytest tests using generated sample PDFs."
7. "Add optional LLM extraction via an OpenAI-compatible API (Groq by default) configured by env vars, falling back to the rule-based extractor when no key is set or the call fails. Show which method parsed each resume."
