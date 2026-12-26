"""Groups extracted skills into interview competencies.

Responsibility: decide WHAT areas the interview should cover and how much each
area matters (its share of the skill mentions in the job description).
Communication & Teamwork and Problem Solving are always included.
"""
from app.job_intelligence.plan_models import Competency, SkillMatch

CATEGORY_TO_COMPETENCY = {
    "language": "Programming",
    "backend": "Backend & APIs",
    "database": "Databases",
    "cloud_devops": "Cloud & DevOps",
    "testing": "Testing & Quality",
    "frontend": "Frontend Development",
    "ai_ml": "AI & Machine Learning",
}

SOFT_SKILL_TO_COMPETENCY = {
    "Communication": "Communication & Teamwork",
    "Teamwork": "Communication & Teamwork",
    "Leadership": "Leadership",
    "Problem Solving": "Problem Solving",
    "Agile": "Agile Delivery",
    "Customer Service": "Customer Service",
}

# Tie-break order when two competencies have the same weight.
PRIORITY = [
    "Programming", "Backend & APIs", "Databases", "Testing & Quality",
    "Cloud & DevOps", "Frontend Development", "AI & Machine Learning",
    "Customer Service", "Communication & Teamwork", "Problem Solving", "Leadership", "Agile Delivery",
]
ALWAYS_INCLUDED = ["Communication & Teamwork", "Problem Solving"]


def map_to_competencies(skills: list[SkillMatch]) -> list[Competency]:
    mentions: dict[str, int] = {}
    skill_names: dict[str, list[str]] = {}

    for skill in skills:
        if skill.category == "soft":
            competency = SOFT_SKILL_TO_COMPETENCY.get(skill.name)
        else:
            competency = CATEGORY_TO_COMPETENCY.get(skill.category)
        if competency is None:  # e.g. tools like Git: recognised, no questions
            continue
        mentions[competency] = mentions.get(competency, 0) + skill.mentions
        skill_names.setdefault(competency, []).append(skill.name)

    for name in ALWAYS_INCLUDED:
        mentions.setdefault(name, 0)
        skill_names.setdefault(name, [])

    total = sum(mentions.values()) or 1
    competencies = [
        Competency(name=name, weight=round(count / total, 3), skills=skill_names[name])
        for name, count in mentions.items()
    ]
    competencies.sort(key=lambda c: (-c.weight, PRIORITY.index(c.name)))
    return competencies
