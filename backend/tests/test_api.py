from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


import pytest

from app.job_intelligence.plan_store import reset_active_plan

JD = (
    "Job Title: Senior Python Developer\nWe need 6+ years of experience with Python, FastAPI, "
    "PostgreSQL and Docker, plus strong communication skills."
)


@pytest.fixture(autouse=True)
def _clean_plan():
    reset_active_plan()
    yield
    reset_active_plan()


def test_create_and_read_active_plan():
    response = client.post("/jobs/plan", json={"job_text": JD})
    assert response.status_code == 200
    plan = response.json()
    assert plan["level"] == "senior" and plan["role_title"] == "Senior Python Developer"
    assert client.get("/jobs/active-plan").json()["role_title"] == "Senior Python Developer"


def test_short_job_text_is_rejected():
    assert client.post("/jobs/plan", json={"job_text": "Hi"}).status_code == 422


def test_plan_from_uploaded_file():
    files = {"file": ("job.txt", JD.encode(), "text/plain")}
    response = client.post("/jobs/plan-from-file", files=files)
    assert response.status_code == 200
    bad = client.post("/jobs/plan-from-file", files={"file": ("job.exe", b"x" * 100, "application/octet-stream")})
    assert bad.status_code == 422
