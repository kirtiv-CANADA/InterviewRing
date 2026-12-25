"""Decides whether an answer needs a follow-up, and what to ask for.

Rule-based on purpose: no extra LLM call means no extra latency. The LLM only
phrases the follow-up. At most one follow-up per question.
"""
import re

from app.job_intelligence.plan_models import PlannedQuestion

MIN_WORDS = 20
STAR_MAX_WORDS = 80
RESULT_CUES = re.compile(
    r"\b(result|resulted|outcome|improved|reduced|increased|saved|delivered|launched|fixed|solved|succeeded|learned)\b|\d+\s*%|\b\d{2,}\b",
    re.IGNORECASE,
)

REASON_TEXT = {
    "too_short": ("very short", "a specific example or a bit more detail"),
    "missing_result": ("missing the outcome", "what the result or outcome was"),
}

FALLBACK_FOLLOW_UPS = {
    "too_short": "Could you give me a specific example, or a bit more detail?",
    "missing_result": "And what was the result in the end?",
}


def follow_up_reason(question: PlannedQuestion, answer: str, already_asked: bool = False) -> str | None:
    if already_asked or question.kind == "intro":
        return None
    words = len(answer.split())
    if words < MIN_WORDS:
        return "too_short"
    if question.kind == "behavioral" and words < STAR_MAX_WORDS and not RESULT_CUES.search(answer):
        return "missing_result"
    return None
