from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SAMPLES = Path(__file__).parent.parent / "samples"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from app import db
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    from app.main import app
    return TestClient(app)


def upload(client, name):
    with open(SAMPLES / name, "rb") as f:
        return client.post("/api/resumes", files={"file": (name, f, "application/pdf")})


def test_extracts_fields(client):
    r = upload(client, "jane_doe.pdf")
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Jane Doe"
    assert data["email"] == "jane.doe@example.com"
    assert data["phone"] == "+1 415-555-0132"
    assert upload(client, "raj_kumar.pdf").json()["phone"] == "+91 98765 43210"
    assert {"Python", "FastAPI", "AWS", "Docker", "Kubernetes"} <= set(data["skills"])
    assert "Go" not in data["skills"] and "R" not in data["skills"]
    assert [j["period"] for j in data["experience"]] == ["Jan 2021 - Present", "Jun 2018 - Dec 2020"]
    assert "Acme Corp" in data["experience"][0]["title"]


def test_store_filter_delete(client):
    jane = upload(client, "jane_doe.pdf").json()
    upload(client, "raj_kumar.pdf")
    assert len(client.get("/api/resumes").json()) == 2
    assert [r["name"] for r in client.get("/api/resumes?skill=React").json()] == ["Raj Kumar"]
    assert client.get("/api/resumes?skill=React&skill=AWS").json() == []
    assert [r["name"] for r in client.get("/api/resumes?q=acme").json()] == ["Jane Doe"]
    assert client.delete(f"/api/resumes/{jane['id']}").status_code == 200
    assert client.get(f"/api/resumes/{jane['id']}").status_code == 404


def test_rejects_non_pdf(client):
    r = client.post("/api/resumes", files={"file": ("x.txt", b"hello", "text/plain")})
    assert r.status_code == 400
