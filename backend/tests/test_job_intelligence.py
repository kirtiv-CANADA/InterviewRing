import pytest

from app.job_intelligence.competency_mapper import map_to_competencies
from app.job_intelligence.experience_analyzer import analyze_experience
from app.job_intelligence.interview_plan_builder import build_plan_from_text, default_plan
from app.job_intelligence.job_parser import JobTextError, parse_job_text
from app.job_intelligence.skill_extractor import extract_skills

SAMPLE_JD = """Job Title: Senior Python Backend Developer
We are looking for a senior backend engineer with 6+ years of experience building APIs.
Requirements:
- Strong Python and FastAPI skills, REST APIs and microservices
- PostgreSQL and Redis experience
- Docker, Kubernetes and AWS
- Unit testing with pytest
- Excellent communication skills and mentoring of junior developers
Nice to have: JavaScript, React.
"""


def names(skills):
    return {s.name for s in skills}


def test_parser_extracts_title_and_rejects_short_text():
    assert parse_job_text(SAMPLE_JD).title == "Senior Python Backend Developer"
    with pytest.raises(JobTextError):
        parse_job_text("Hi")


def test_parser_strips_html():
    job = parse_job_text(
        "<p>Job Title: <b>QA Engineer</b></p><ul><li>Selenium</li></ul><p>Need 2 years experience with test automation.</p>"
    )
    assert job.title == "QA Engineer"
    assert "<" not in job.text


def test_skill_extraction():
    found = names(extract_skills(SAMPLE_JD))
    assert {"Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "Kubernetes", "AWS",
            "Unit Testing", "REST APIs", "Microservices", "JavaScript", "React"} <= found
    assert "Java" not in found  # "JavaScript" must not match "Java"


def test_dotnet_and_csharp_are_recognised():
    found = names(extract_skills("Experience with C#, ASP.NET Core and .NET 8, plus SQL Server."))
    assert {"C#", "ASP.NET", ".NET", "SQL Server"} <= found


def test_experience_levels():
    assert analyze_experience(SAMPLE_JD, "Senior Python Backend Developer").level == "senior"
    assert analyze_experience("2 years of experience in Python", "Developer").level == "junior"
    mid = analyze_experience("Requires 4 years of experience", "Developer")
    assert (mid.level, mid.years_required) == ("mid", 4)
    assert analyze_experience("Python developer wanted", "Developer").level == "mid"


def test_competencies_always_include_behavioral_defaults():
    competencies = {c.name for c in map_to_competencies(extract_skills(SAMPLE_JD))}
    assert {"Programming", "Backend & APIs", "Databases", "Cloud & DevOps",
            "Communication & Teamwork", "Problem Solving"} <= competencies
    only_python = {c.name for c in map_to_competencies(extract_skills("We use Python every day."))}
    assert {"Communication & Teamwork", "Problem Solving"} <= only_python


def test_plan_shape():
    plan = build_plan_from_text(SAMPLE_JD, 6)
    assert plan.level == "senior"
    assert len(plan.questions) == 6
    assert plan.questions[0].kind == "intro"
    assert sum(q.kind == "behavioral" for q in plan.questions) >= 2
    assert sum(q.kind == "technical" for q in plan.questions) >= 2
    assert len({q.text for q in plan.questions}) == 6  # no duplicate questions
    assert all("{skill}" not in q.text for q in plan.questions)


def test_plan_without_technical_skills_still_works():
    plan = build_plan_from_text("Job Title: Team Member\nFriendly person who loves helping people every day.", 5)
    assert len(plan.questions) == 5


def test_default_plan_is_available():
    assert default_plan().role_title == "Software Developer"
    assert len(default_plan().questions) == 6


def test_customer_service_role_gets_customer_questions():
    from app.job_intelligence.presets import get_preset_text
    plan = build_plan_from_text(get_preset_text("customer_service"), 6)
    assert plan.level == "junior"
    assert "Customer Service" in plan.competencies
    assert all(q.kind in ("intro", "behavioral") for q in plan.questions)
    assert len(plan.questions) == 6


def test_rotation_changes_questions():
    text = SAMPLE_JD
    first = {q.text for q in build_plan_from_text(text, 6, rotation=0).questions}
    second = {q.text for q in build_plan_from_text(text, 6, rotation=1).questions}
    assert first != second
