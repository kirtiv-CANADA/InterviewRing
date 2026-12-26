"""Operations the interviewer can perform on an interview.

These are plain Python functions called by the orchestrator (deterministic
control keeps latency low and behaviour testable). Their names match the
tools an LLM could call if you later move to model-driven tool calling.
"""
from app.interview_engine.interview_state import AnswerRecord, InterviewState
from app.job_intelligence.plan_models import PlannedQuestion


def next_question(state: InterviewState) -> PlannedQuestion | None:
    """Advance to the next planned question and open an answer record for it."""
    index = state.question_index + 1
    if index >= len(state.plan.questions):
        return None
    state.question_index = index
    question = state.plan.questions[index]
    state.answers.append(
        AnswerRecord(
            question_id=question.id,
            question_text=question.text,
            competency=question.competency,
            kind=question.kind,
        )
    )
    return question


def save_answer(
    state: InterviewState, text: str, skipped: bool = False, seconds: float | None = None
) -> AnswerRecord | None:
    record = state.current_answer
    if record is not None:
        record.answer = text
        record.skipped = skipped
        record.answer_seconds = seconds
    return record


def save_follow_up(state: InterviewState, follow_up_question: str) -> None:
    if state.current_answer is not None:
        state.current_answer.follow_up_question = follow_up_question


def save_follow_up_answer(state: InterviewState, text: str, seconds: float | None = None) -> None:
    if state.current_answer is not None:
        state.current_answer.follow_up_answer = text
        state.current_answer.follow_up_seconds = seconds


def finish_interview(state: InterviewState) -> dict:
    """Summary used later by the evaluation module."""
    answered = [a for a in state.answers if a.answer and not a.skipped]
    return {
        "call_sid": state.call_sid,
        "role_title": state.plan.role_title,
        "questions_asked": len(state.answers),
        "questions_answered": len(answered),
        "questions_skipped": sum(1 for a in state.answers if a.skipped),
    }
