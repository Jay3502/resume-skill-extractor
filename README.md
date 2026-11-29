# Resume Skill Extractor

Upload a PDF resume, get structured data back (name, email, phone, skills, work experience), browse saved resumes and filter them by skill tags.

## Run

```bash
docker compose up --build
# open http://localhost:8000
```

Data lives in the `resume-data` Docker volume, so it survives container restarts. Demo PDFs are in `samples/`.

## How it works

```
Browser (app/static/index.html)
   │  POST /api/resumes (multipart PDF)
   ▼
FastAPI (app/main.py) ──► pypdf: PDF → text ──► extractor.py: text → JSON ──► SQLite (app/db.py)
```

| File | Role |
|---|---|
| `app/extractor.py` | All parsing logic: regex for email/phone, first short line = name, skills from a vocabulary list, experience from the "Experience" section (a line with a date range starts a new job) |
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

- **Rule-based, no LLM**: deterministic, free, offline and fast; easy to explain and test.
- **JSON column in SQLite**: the schema of extracted data can evolve without migrations; filtering is done in Python, which is fine at this scale.
- **No frontend build step**: one HTML file, so the Docker image is a single small Python image.

## Limitations / what could improve

- Scanned (image-only) PDFs return a clear error; OCR (e.g. Tesseract) would fix this.
- Skills only match the built-in vocabulary in `extractor.py`; unknown skills are missed.
- Name detection assumes the name is near the top; experience parsing needs an "Experience" heading and date ranges like `Jan 2021 - Present`.
- Unusual multi-column layouts can scramble text order. An LLM fallback could handle messy resumes.
- Tag filtering loads all rows; for thousands of resumes, move filtering into SQL (e.g. a skills join table).

## Tests

```bash
pip install -r requirements.txt pytest httpx fpdf2
python samples/make_samples.py   # regenerate demo PDFs
pytest -q
```
