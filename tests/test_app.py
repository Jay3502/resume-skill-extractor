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
    assert r.json()["extracted_by"] == "rules"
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


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        content = '{"name": "Jane Doe", "email": "jane.doe@example.com", "phone": null, ' \
                  '"skills": ["Python", "Team Leadership", "Python"], ' \
                  '"experience": [{"title": "Senior Software Engineer, Acme Corp", "period": "Jan 2021 - Present", "details": ["Built APIs"]}]}'
        return {"choices": [{"message": {"content": content}}]}


def test_llm_extraction(client, monkeypatch):
    from app import llm
    monkeypatch.setattr(llm, "API_KEY", "test-key")
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: FakeResponse())
    data = upload(client, "jane_doe.pdf").json()
    assert data["extracted_by"].startswith("LLM")
    assert data["skills"] == ["Python", "Team Leadership"]
    assert client.get("/api/resumes?skill=team leadership").json()[0]["name"] == "Jane Doe"


def test_llm_failure_falls_back_to_rules(client, monkeypatch):
    from app import llm

    def boom(*a, **k):
        raise llm.httpx.ConnectError("offline")

    monkeypatch.setattr(llm, "API_KEY", "test-key")
    monkeypatch.setattr(llm.httpx, "post", boom)
    data = upload(client, "jane_doe.pdf").json()
    assert data["extracted_by"] == "rules"
    assert data["name"] == "Jane Doe"


def test_name_skips_label_lines_and_falls_back_to_email():
    from app.extractor import extract
    text = "Languages: Python, C++\njayant.tatineni@gmail.com | +91 7827822988\nExperience\n"
    assert extract(text)["name"] == "Jayant Tatineni"
    assert extract("Jane Doe\njane@example.com\n")["name"] == "Jane Doe"
    assert extract("Summary\nBuilt things, shipped stuff\njdoe@example.com\n")["name"] is None


def test_experience_strips_glyphs_and_joins_wrapped_lines():
    from app.extractor import extract
    text = (
        "Experience\n"
        "Machine Learning Engineer – Quantiphi Analytics Aug 2024 - Present\n"
        "\uf0b7 Built document pipelines using RAG, enabling high-\n"
        "accuracy information extraction across varied\n"
        "insurance policy formats.\n"
        "\uf0b7 Deployed models on GCP\n"
        "Education\n"
    )
    job = extract(text)["experience"][0]
    assert job["title"] == "Machine Learning Engineer – Quantiphi Analytics"
    assert job["details"] == [
        "Built document pipelines using RAG, enabling high-accuracy information extraction across varied insurance policy formats.",
        "Deployed models on GCP",
    ]
