"""Interview state machine: phases, allowed transitions and per-call data."""
from dataclasses import dataclass, field
from enum import Enum

from app.job_intelligence.plan_models import InterviewPlan, PlannedQuestion


class Phase(str, Enum):
    INTRO = "intro"              # waiting for the caller to say they are ready
    QUESTIONING = "questioning"  # a main question has been asked
    FOLLOW_UP = "follow_up"      # a follow-up to the current question was asked
    CLOSING = "closing"          # saying goodbye
    COMPLETED = "completed"


ALLOWED_TRANSITIONS: dict[Phase, set[Phase]] = {
    Phase.INTRO: {Phase.QUESTIONING, Phase.CLOSING},
    Phase.QUESTIONING: {Phase.QUESTIONING, Phase.FOLLOW_UP, Phase.CLOSING},
    Phase.FOLLOW_UP: {Phase.QUESTIONING, Phase.CLOSING},
    Phase.CLOSING: {Phase.COMPLETED},
    Phase.COMPLETED: set(),
}


class InvalidTransition(Exception):
    pass


@dataclass
class AnswerRecord:
    question_id: str
    question_text: str
    competency: str
    kind: str
    answer: str = ""
    follow_up_question: str = ""
    follow_up_answer: str = ""
    skipped: bool = False
    answer_seconds: float | None = None       # speaking time, when known (web practice)
    follow_up_seconds: float | None = None


@dataclass
class InterviewState:
    call_sid: str
    plan: InterviewPlan
    phase: Phase = Phase.INTRO
    question_index: int = -1
    caller_turns: int = 0
    answers: list[AnswerRecord] = field(default_factory=list)
    transcript: list[tuple[str, str]] = field(default_factory=list)  # (role, text)

    def transition(self, new_phase: Phase) -> None:
        if new_phase not in ALLOWED_TRANSITIONS[self.phase]:
            raise InvalidTransition(f"{self.phase.value} -> {new_phase.value}")
        self.phase = new_phase

    def add_transcript(self, role: str, text: str) -> None:
        self.transcript.append((role, text))

    @property
    def current_question(self) -> PlannedQuestion | None:
        if 0 <= self.question_index < len(self.plan.questions):
            return self.plan.questions[self.question_index]
        return None

    @property
    def current_answer(self) -> AnswerRecord | None:
        return self.answers[-1] if self.answers else None
