# Resume Skill Extractor

Upload a PDF resume, get structured data back (name, email, phone, skills, work experience), browse saved resumes and filter them by skill tags.

## Run

```bash
docker compose up --build
# open http://localhost:8000
```

### Optional: LLM extraction

Create a `.env` file next to `docker-compose.yml` (it is git-ignored, so your key stays local):

```bash
LLM_API_KEY=your-key            # free key: https://console.groq.com/keys
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
# OpenAI: LLM_BASE_URL=https://api.openai.com/v1  LLM_MODEL=gpt-4o-mini
# Ollama: LLM_BASE_URL=http://host.docker.internal:11434/v1  LLM_MODEL=llama3.1  LLM_API_KEY=ollama
```

Then run `docker compose up --build`.

With a key set, an LLM (Groq `llama-3.3-70b-versatile` by default; any OpenAI-compatible API works) extracts the fields and finds skills outside the built-in list. With no key, or if the call fails, the rule-based extractor is used. The summary view shows which one parsed each resume ("Parsed by").

Data lives in the `resume-data` Docker volume, so it survives container restarts. Demo PDFs are in `samples/`.

## How it works

```
Browser (app/static/index.html)
   │  POST /api/resumes (multipart PDF)
   ▼
FastAPI (app/main.py) ──► pypdf: PDF → text ──► llm.py (if key set) or extractor.py: text → JSON ──► SQLite (app/db.py)
```

| File | Role |
|---|---|
| `app/extractor.py` | All parsing logic: regex for email/phone, first short line = name, skills from a vocabulary list, experience from the "Experience" section (a line with a date range starts a new job) |
| `app/llm.py` | Optional LLM extraction: one HTTP call to an OpenAI-compatible `/chat/completions` endpoint in JSON mode, then the reply is cleaned into the same shape as the rule output |
| `app/db.py` | SQLite: one table, extracted fields stored as a JSON column |
| `app/main.py` | API: upload, list (with `?skill=` tag filter and `?q=` search), get, delete; serves the UI |
| `app/static/index.html` | Single-page UI in vanilla JS: drag-and-drop upload, summary view, skill tag chips, search |

### API

| Method | Path | Notes |
|---|---|---|
| POST | `/api/resumes` | form field `file` (PDF) → extracted + saved record |
| GET | `/api/resumes?skill=Python&skill=AWS&q=acme` | resumes having ALL listed skills and matching text |
| GET | `/api/resumes/{id}` | one record |
| DELETE | `/api/resumes/{id}` | remove |

Interactive docs: http://localhost:8000/docs

## Design choices

- **Rules first, LLM optional**: the rule-based extractor is deterministic, free and works offline; the LLM handles messy layouts and unknown skills. `parse()` in `main.py` tries the LLM and falls back to rules on any error, so the app never breaks because of an API outage or a missing key.
- **Plain HTTP instead of an SDK**: `httpx` + the OpenAI-compatible format means switching between Groq, OpenAI and local Ollama is only an environment variable change.
- **JSON column in SQLite**: the schema of extracted data can evolve without migrations; filtering is done in Python, which is fine at this scale.
- **No frontend build step**: one HTML file, so the Docker image is a single small Python image.

## Limitations / what could improve

- Scanned (image-only) PDFs return a clear error; OCR (e.g. Tesseract) would fix this.
- Rule mode: skills only match the built-in vocabulary in `extractor.py`; unknown skills are missed.
- LLM mode: needs a network/API key, is slower (a few seconds per resume), and its skill names can vary ("JS" vs "JavaScript"), which fragments the tag filter. Normalising names against the vocabulary would help.
- Name detection assumes the name is near the top (lines with ":", ",", digits or contact info are skipped; falls back to the email, e.g. `jayant.tatineni@` → "Jayant Tatineni"); experience parsing needs an "Experience" heading and date ranges like `Jan 2021 - Present`.
- Unusual multi-column layouts can scramble text order (the LLM copes better than the rules).
- Tag filtering loads all rows; for thousands of resumes, move filtering into SQL (e.g. a skills join table).

## Tests

```bash
pip install -r requirements.txt pytest fpdf2
python samples/make_samples.py   # regenerate demo PDFs
pytest -q
```
