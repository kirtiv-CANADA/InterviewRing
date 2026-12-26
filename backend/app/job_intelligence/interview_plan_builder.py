"""Builds a structured interview plan from a job description.

Plan shape (default 6 questions): 1 intro, 3 technical, 2 behavioral,
interleaved. Question difficulty follows the seniority level.
"""
from app.integrations.question_bank import get_question, is_behavioral
from app.job_intelligence.competency_mapper import map_to_competencies
from app.job_intelligence.experience_analyzer import analyze_experience
from app.job_intelligence.job_parser import parse_job_text
from app.job_intelligence.plan_models import (
    Competency, ExperienceProfile, InterviewPlan, ParsedJob, PlannedQuestion, SkillMatch,
)
from app.job_intelligence.skill_extractor import extract_skills

LEVEL_INDEX = {"junior": 0, "mid": 1, "senior": 2}

DEFAULT_JOB_TEXT = (
    "Job Title: Software Developer\n"
    "We are looking for a software developer with 2 years of experience in Python, "
    "REST APIs, SQL databases, Git and automated unit testing. You will work in an "
    "Agile team, so strong communication and problem solving skills are important."
)


def _pick(
    competencies: list[Competency], count: int, level_idx: int, used: set[str], rotation: int = 0
) -> list[tuple[Competency, str]]:
    """Choose `count` questions, cycling through competencies, never repeating text."""
    picked: list[tuple[Competency, str]] = []
    uses: dict[str, int] = {}
    if not competencies:
        return picked
    for i in range(count):
        competency = competencies[i % len(competencies)]
        skill = competency.skills[0] if competency.skills else ""
        for attempt in range(3):
            index = level_idx + rotation + uses.get(competency.name, 0) + attempt
            text = get_question(competency.name, index, skill)
            if text and text not in used:
                used.add(text)
                uses[competency.name] = uses.get(competency.name, 0) + 1
                picked.append((competency, text))
                break
    return picked


def build_plan(
    job: ParsedJob,
    skills: list[SkillMatch],
    competencies: list[Competency],
    experience: ExperienceProfile,
    total_questions: int = 6,
    rotation: int = 0,
) -> InterviewPlan:
    total_questions = max(3, min(total_questions, 10))
    level_idx = LEVEL_INDEX[experience.level]
    technical = [c for c in competencies if not is_behavioral(c.name)]
    behavioral = [c for c in competencies if is_behavioral(c.name)]

    remaining = total_questions - 1  # one slot is the intro question
    if not technical:
        behavioral_count, technical_count = remaining, 0
    else:
        behavioral_count = 2 if remaining >= 3 else 1
        technical_count = remaining - behavioral_count

    used: set[str] = set()
    tech_picks = _pick(technical, technical_count, level_idx, used, rotation)
    beh_picks = _pick(behavioral, behavioral_count, level_idx, used, rotation)

    questions = [
        PlannedQuestion(
            id="q1",
            text=f"To start, please tell me a little about yourself and why you are interested in this {job.title} role.",
            competency="Introduction",
            kind="intro",
        )
    ]
    ordered: list[tuple[Competency, str, str]] = []
    tech_queue = [(c, t, "technical") for c, t in tech_picks]
    beh_queue = [(c, t, "behavioral") for c, t in beh_picks]
    while tech_queue or beh_queue:
        if tech_queue:
            ordered.append(tech_queue.pop(0))
        if beh_queue:
            ordered.append(beh_queue.pop(0))
    for number, (competency, text, kind) in enumerate(ordered, start=2):
        questions.append(PlannedQuestion(id=f"q{number}", text=text, competency=competency.name, kind=kind))

    return InterviewPlan(
        role_title=job.title,
        level=experience.level,
        skills_found=[s.name for s in skills],
        competencies=[c.name for c in competencies],
        questions=questions,
    )


def build_plan_from_text(raw_text: str, total_questions: int = 6, rotation: int = 0) -> InterviewPlan:
    """Full pipeline: parse -> extract skills -> map -> analyze -> plan."""
    job = parse_job_text(raw_text)
    skills = extract_skills(job.text)
    competencies = map_to_competencies(skills)
    experience = analyze_experience(job.text, job.title)
    return build_plan(job, skills, competencies, experience, total_questions, rotation)


_default_plan: InterviewPlan | None = None


def default_plan() -> InterviewPlan:
    """Generic software-developer plan used when no job description was submitted."""
    global _default_plan
    if _default_plan is None:
        _default_plan = build_plan_from_text(DEFAULT_JOB_TEXT)
    return _default_plan
