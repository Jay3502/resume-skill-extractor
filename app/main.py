import logging
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from . import db, llm
from .extractor import extract, pdf_to_text

app = FastAPI(title="Resume Skill Extractor")
INDEX = Path(__file__).parent / "static" / "index.html"
log = logging.getLogger("uvicorn.error")


def parse(text: str) -> dict:
    """Use the LLM when configured; fall back to the rule-based extractor if it is off or fails."""
    if llm.enabled():
        try:
            return {**llm.extract_with_llm(text), "extracted_by": f"LLM ({llm.MODEL})"}
        except Exception as exc:
            log.warning("LLM extraction failed, using rules: %s", exc)
    return {**extract(text), "extracted_by": "rules"}


@app.get("/")
def index():
    return FileResponse(INDEX)


@app.post("/api/resumes")
async def upload(file: UploadFile = File(...)):
    content = await file.read()
    if not file.filename.lower().endswith(".pdf") or not content.startswith(b"%PDF"):
        raise HTTPException(400, "Please upload a PDF file")
    try:
        text = pdf_to_text(content)
    except Exception:
        raise HTTPException(400, "Could not read this PDF")
    if not text.strip():
        raise HTTPException(422, "No text found (scanned/image PDFs are not supported)")
    return db.save(file.filename, await run_in_threadpool(parse, text))


@app.get("/api/resumes")
def list_resumes(skill: list[str] = Query(default=[]), q: str = ""):
    """Filter by skill tags (resume must have ALL of them) and free-text search."""
    wanted = {s.lower() for s in skill}
    results = []
    for r in db.list_all():
        if not wanted <= {s.lower() for s in r["skills"]}:
            continue
        if q and q.lower() not in " ".join(str(v) for v in r.values()).lower():
            continue
        results.append(r)
    return results


@app.get("/api/resumes/{resume_id}")
def get_resume(resume_id: int):
    r = db.get(resume_id)
    if not r:
        raise HTTPException(404, "Resume not found")
    return r


@app.delete("/api/resumes/{resume_id}")
def delete_resume(resume_id: int):
    if not db.delete(resume_id):
        raise HTTPException(404, "Resume not found")
    return {"deleted": resume_id}
