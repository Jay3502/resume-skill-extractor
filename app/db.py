import json
import os
import sqlite3

DB_PATH = os.environ.get("DB_PATH", "data/resumes.db")


def connect():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            data TEXT NOT NULL,
            uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    return conn


def _row(r):
    return {"id": r["id"], "filename": r["filename"], "uploaded_at": r["uploaded_at"], **json.loads(r["data"])}


def save(filename: str, data: dict) -> dict:
    with connect() as conn:
        cur = conn.execute("INSERT INTO resumes (filename, data) VALUES (?, ?)", (filename, json.dumps(data)))
        return get(cur.lastrowid, conn)


def get(resume_id: int, conn=None):
    conn = conn or connect()
    r = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
    return _row(r) if r else None


def list_all():
    with connect() as conn:
        return [_row(r) for r in conn.execute("SELECT * FROM resumes ORDER BY id DESC")]


def delete(resume_id: int) -> bool:
    with connect() as conn:
        return conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,)).rowcount > 0
