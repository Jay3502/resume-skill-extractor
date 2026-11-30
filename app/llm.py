"""Optional LLM extraction through any OpenAI-compatible chat API (Groq, OpenAI, Ollama...)."""
import json
import os

import httpx

API_KEY = os.environ.get("LLM_API_KEY", "")
BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.environ.get("LLM_MODEL", "llama-3.3-70b-versatile")

PROMPT = """Extract structured data from this resume. Reply with JSON only, using exactly these keys:
{"name": string|null, "email": string|null, "phone": string|null,
 "skills": [string],
 "experience": [{"title": "role, company", "period": "start - end", "details": [string]}]}
Skills: short canonical names of technical and professional skills (e.g. "Python", "AWS", "Project Management").
Use null or [] when something is missing. Do not invent data.

Resume:
"""


def enabled() -> bool:
    return bool(API_KEY)


def extract_with_llm(text: str) -> dict:
    response = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={
            "model": MODEL,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": PROMPT + text[:15000]}],
        },
        timeout=60,
    )
    response.raise_for_status()
    data = json.loads(response.json()["choices"][0]["message"]["content"])
    return {
        "name": data.get("name") or None,
        "email": data.get("email") or None,
        "phone": data.get("phone") or None,
        "skills": list(dict.fromkeys(str(s).strip() for s in data.get("skills") or [] if str(s).strip())),
        "experience": [
            {
                "title": str(job.get("title") or ""),
                "period": str(job.get("period") or ""),
                "details": [str(d) for d in job.get("details") or []],
            }
            for job in data.get("experience") or []
            if isinstance(job, dict)
        ],
    }
