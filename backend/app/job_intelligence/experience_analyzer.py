"""Works out the seniority level a job expects.

Order of evidence: (1) words in the job title, (2) "N years of experience"
lines, (3) default to mid. Body text is deliberately NOT scanned for words like
"junior" because phrases such as "mentor junior developers" would mislead.
"""
import re

from app.job_intelligence.plan_models import ExperienceProfile

_SENIOR = re.compile(r"\b(senior|sr|lead|staff|principal)\b", re.IGNORECASE)
_JUNIOR = re.compile(
    r"\b(junior|jr|entry[- ]level|intern|internship|new grad|graduate)\b", re.IGNORECASE
)
_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:years|yrs)\b", re.IGNORECASE)


def _years_required(text: str) -> int | None:
    values: list[int] = []
    for line in text.split("\n"):
        if "experience" in line.lower():
            values.extend(int(m.group(1)) for m in _YEARS.finditer(line))
    return min(values) if values else None


def _level_from_years(years: int) -> str:
    if years <= 2:
        return "junior"
    if years <= 5:
        return "mid"
    return "senior"


def analyze_experience(text: str, title: str = "") -> ExperienceProfile:
    years = _years_required(text)

    match = _SENIOR.search(title)
    if match:
        return ExperienceProfile("senior", years, f'job title contains "{match.group(0)}"')
    match = _JUNIOR.search(title)
    if match:
        return ExperienceProfile("junior", years, f'job title contains "{match.group(0)}"')
    if years is not None:
        return ExperienceProfile(_level_from_years(years), years, f"{years}+ years of experience requested")
    return ExperienceProfile("mid", None, "no seniority signals found, defaulted to mid")
