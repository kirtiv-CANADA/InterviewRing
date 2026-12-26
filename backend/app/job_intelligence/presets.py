"""Ready-made roles for daily practice (no job description needed)."""
from app.job_intelligence.interview_plan_builder import DEFAULT_JOB_TEXT

PRESETS: dict[str, tuple[str, str]] = {
    "software_developer": ("Software Developer (general)", DEFAULT_JOB_TEXT),
    "backend_developer": (
        "Backend Developer",
        "Job Title: Backend Developer\nWe need 3 years of experience with Python, FastAPI, REST APIs, "
        "PostgreSQL, Redis, Docker and AWS. You will write unit tests, work with a team and solve "
        "production problems. Strong communication skills required.",
    ),
    "frontend_developer": (
        "Frontend Developer",
        "Job Title: Frontend Developer\nWe need 2 years of experience with React, TypeScript, HTML, CSS "
        "and Tailwind. You will build responsive interfaces, write unit tests with Jest and collaborate "
        "with designers. Strong communication and problem solving skills required.",
    ),
    "fullstack_developer": (
        "Full-Stack Developer",
        "Job Title: Full-Stack Developer\nWe need 3 years of experience with React, Node.js, TypeScript, "
        "PostgreSQL and Docker. You will build REST APIs, write tests, work in an Agile team and "
        "communicate clearly with stakeholders.",
    ),
    "customer_service": (
        "Customer Service / Call Centre (entry level)",
        "Job Title: Entry-level Customer Service Representative\nCall centre role. You will answer customer "
        "calls, solve problems, stay calm and polite, and work with your team. Strong communication and "
        "customer service skills are important. No experience required.",
    ),
}


def list_presets() -> list[dict[str, str]]:
    return [{"id": key, "title": title} for key, (title, _) in PRESETS.items()]


def get_preset_text(preset_id: str) -> str | None:
    entry = PRESETS.get(preset_id)
    return entry[1] if entry else None
