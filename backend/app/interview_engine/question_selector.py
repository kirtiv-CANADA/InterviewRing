"""Chooses what happens next: which question, and what the caller meant."""
import re
from enum import Enum

from app.interview_engine import tools
from app.interview_engine.interview_state import InterviewState
from app.job_intelligence.plan_models import PlannedQuestion


class Intent(str, Enum):
    ANSWER = "answer"
    REPEAT = "repeat"
    SKIP = "skip"
    STOP = "stop"


_REPEAT = re.compile(
    r"\b(repeat|say that again|say it again|come again|pardon|didn'?t (?:hear|catch)|can you say)\b", re.I
)
_SKIP = re.compile(r"^\W*(skip|pass|next question|next one|i (?:don'?t|do not) know)\b", re.I)
_STOP = re.compile(
    r"\b(stop the interview|end the interview|finish the interview|end the call|let'?s stop|i want to stop|i'?m done|i am done)\b", re.I
)


def classify_caller_input(text: str) -> Intent:
    """Detect short control phrases. Long replies are always treated as answers,
    so "I'm done with the migration and then..." is not mistaken for STOP."""
    words = len(text.split())
    if words <= 10:
        if _STOP.search(text):
            return Intent.STOP
        if _REPEAT.search(text):
            return Intent.REPEAT
    if words <= 8 and _SKIP.search(text):
        return Intent.SKIP
    return Intent.ANSWER


def select_next_question(state: InterviewState) -> PlannedQuestion | None:
    """Next question in plan order (None when the plan is finished)."""
    return tools.next_question(state)
