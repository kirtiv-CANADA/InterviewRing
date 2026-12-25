"""Data structures shared by job intelligence and the interview engine."""
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ParsedJob:
    title: str
    text: str


@dataclass
class SkillMatch:
    name: str
    category: str
    mentions: int


@dataclass
class Competency:
    name: str
    weight: float                      # share of all skill mentions (0..1)
    skills: list[str] = field(default_factory=list)


@dataclass
class ExperienceProfile:
    level: str                         # "junior" | "mid" | "senior"
    years_required: int | None
    evidence: str


@dataclass
class PlannedQuestion:
    id: str
    text: str
    competency: str
    kind: str                          # "intro" | "technical" | "behavioral"


@dataclass
class InterviewPlan:
    role_title: str
    level: str
    skills_found: list[str]
    competencies: list[str]
    questions: list[PlannedQuestion]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
