"""Turn a PDF resume into structured data using plain regex + a skills vocabulary."""
import io
import re

from pypdf import PdfReader

SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Ruby", "PHP",
    "Kotlin", "Swift", "Scala", "R", "SQL", "HTML", "CSS", "Bash",
    "React", "Angular", "Vue", "Node.js", "Next.js", "Express", "Django", "Flask", "FastAPI",
    "Spring", "Spring Boot", ".NET", "Rails",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Elasticsearch", "Kafka",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Jenkins", "CI/CD", "Git", "Linux",
    "Machine Learning", "Deep Learning", "NLP", "TensorFlow", "PyTorch", "scikit-learn",
    "Pandas", "NumPy", "Spark", "Tableau", "Power BI", "Excel",
    "REST", "GraphQL", "Microservices", "Agile", "Scrum", "Figma",
]

SECTION_HEADERS = {
    "experience": ["experience", "work experience", "professional experience", "employment", "work history"],
    "other": ["education", "skills", "technical skills", "projects", "certifications", "summary",
              "objective", "awards", "languages", "interests", "publications", "profile"],
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"\+?\(?\d[\d\s().-]{7,}\d")
DATE_RANGE_RE = re.compile(
    r"((?:[A-Za-z]{3,9}\.?\s+)?\d{4})\s*(?:-|–|—|to)\s*((?:[A-Za-z]{3,9}\.?\s+)?\d{4}|present|current|now)",
    re.IGNORECASE,
)


BULLET_RE = re.compile(r"^[\s\u2022\u2023\u2043\u2219\u25aa\u25a0\u25cf\u25e6\u00b7*\-–\ue000-\uf8ff\ufffd]+")
JUNK_RE = re.compile(r"[\ue000-\uf8ff\ufffd]")  # icon-font glyphs pypdf can't map (e.g. Symbol-font bullets)


def pdf_to_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _header_kind(line: str):
    key = line.strip().strip(":").lower()
    for kind, names in SECTION_HEADERS.items():
        if key in names:
            return kind
    return None


def find_phone(text: str):
    """First digit run that looks like a phone number (10-15 digits, so date ranges are skipped)."""
    for match in PHONE_RE.finditer(text):
        if 10 <= sum(c.isdigit() for c in match.group(0)) <= 15:
            return match.group(0).strip()
    return None


NAME_WORD_RE = re.compile(r"[A-Za-z][A-Za-z.'-]*")


def name_from_email(email):
    """jayant.tatineni@x.com -> Jayant Tatineni (only when the local part has 2+ words)."""
    parts = [p for p in re.split(r"[._-]+", re.sub(r"\d", "", email.split("@")[0])) if p]
    return " ".join(p.capitalize() for p in parts) if len(parts) >= 2 else None


def extract_name(lines, email=None):
    """First short line near the top made only of name-like words; else derive it from the email."""
    for line in lines[:5]:
        if _header_kind(line) or any(c in line for c in ":,|@") or any(c.isdigit() for c in line):
            continue
        words = line.split()
        if 1 < len(words) <= 4 and all(NAME_WORD_RE.fullmatch(w) for w in words):
            return line.strip()
    return name_from_email(email) if email else None


def extract_skills(text: str):
    found = []
    for skill in SKILLS:
        pattern = r"(?<![\w+#.])" + re.escape(skill) + r"(?![\w+#])"
        if re.search(pattern, text, re.IGNORECASE):
            found.append(skill)
    return found


def extract_experience(lines):
    """Within the Experience section, a line containing a date range starts a new job.
    If a job's details use bullets, lines without a bullet are wrapped text and get joined back."""
    jobs, in_section, bulleted = [], False, False
    for line in lines:
        kind = _header_kind(line)
        if kind:
            in_section = kind == "experience"
            continue
        if not in_section:
            continue
        match = DATE_RANGE_RE.search(line)
        if match:
            title = JUNK_RE.sub("", line[: match.start()] + line[match.end():]).strip(" |,-–—")
            jobs.append({"title": title, "period": f"{match.group(1)} - {match.group(2)}", "details": []})
            bulleted = False
            continue
        has_bullet = bool(BULLET_RE.match(line))
        text = JUNK_RE.sub("", BULLET_RE.sub("", line)).strip()
        if not text:
            continue
        if not jobs:
            jobs.append({"title": text, "period": "", "details": []})
            continue
        details = jobs[-1]["details"]
        if details and bulleted and not has_bullet:
            details[-1] += text if details[-1].endswith("-") else " " + text
        else:
            details.append(text)
            bulleted = bulleted or has_bullet
    return jobs


def extract(text: str) -> dict:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    email = EMAIL_RE.search(text)
    email = email.group(0) if email else None
    return {
        "name": extract_name(lines, email),
        "email": email,
        "phone": find_phone(text),
        "skills": extract_skills(text),
        "experience": extract_experience(lines),
    }
