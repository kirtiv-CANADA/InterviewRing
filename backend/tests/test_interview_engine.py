import asyncio

from app.integrations.llm_client import LLMClient, LLMError
from app.interview_engine.interview_agent import InterviewAgent, clean_for_speech
from app.interview_engine.interview_orchestrator import InterviewOrchestrator
from app.interview_engine.interview_state import InvalidTransition, InterviewState, Phase
from app.interview_engine.question_selector import Intent, classify_caller_input
from app.job_intelligence.interview_plan_builder import build_plan_from_text, default_plan
import pytest

LONG_ANSWER = (
    "I worked on a project with my team where I built the feature end to end. I wrote the code, "
    "tested it carefully, and the result was that response time improved by 40 percent for all of our users."
)


class StubLLM(LLMClient):
    def __init__(self, text="**Great.** Next question please?"):
        self.text, self.calls = text, []

    async def generate(self, system, messages, max_tokens=200):
        self.calls.append((system, messages))
        return self.text


class BrokenLLM(LLMClient):
    async def generate(self, system, messages, max_tokens=200):
        raise LLMError("boom")


def make(llm=None, max_turns=40):
    plan = build_plan_from_text(
        "Job Title: Python Developer\nNeed 3 years of experience with Python, FastAPI, PostgreSQL, Docker and unit testing. Good communication skills.", 6
    )
    return InterviewOrchestrator(InterviewAgent(llm), lambda: plan, max_turns), plan


def run(coro):
    return asyncio.run(coro)


def test_intent_classification():
    assert classify_caller_input("Can you repeat that please") == Intent.REPEAT
    assert classify_caller_input("I don't know") == Intent.SKIP
    assert classify_caller_input("let's stop the interview") == Intent.STOP
    long_text = "I'm done with the migration and then I deployed the service to production after testing it for a week."
    assert classify_caller_input(long_text) == Intent.ANSWER


def test_state_machine_rejects_invalid_transition():
    state = InterviewState("CA1", default_plan())
    with pytest.raises(InvalidTransition):
        state.transition(Phase.COMPLETED)


def test_full_interview_flow_with_fallback_text():
    orch, plan = make()
    first = run(orch.handle_turn("CA1", "yes I am ready"))
    assert plan.questions[0].text in first.reply
    assert first.phase == Phase.QUESTIONING

    second = run(orch.handle_turn("CA1", LONG_ANSWER))  # intro never gets a follow-up
    assert plan.questions[1].text in second.reply

    short = run(orch.handle_turn("CA1", "I used it once"))
    assert short.phase == Phase.FOLLOW_UP

    after_follow_up = run(orch.handle_turn("CA1", "no"))  # only one follow-up per question
    assert after_follow_up.phase == Phase.QUESTIONING
    assert plan.questions[2].text in after_follow_up.reply

    result = after_follow_up
    for _ in range(10):
        if result.finished:
            break
        result = run(orch.handle_turn("CA1", LONG_ANSWER))
    assert result.finished and result.phase == Phase.COMPLETED

    state = orch.get_state("CA1")
    assert len(state.answers) == 6
    again = run(orch.handle_turn("CA1", "hello?"))
    assert again.finished and "complete" in again.reply.lower()


def test_repeat_skip_and_stop():
    orch, plan = make()
    run(orch.handle_turn("CA2", "ready"))
    repeated = run(orch.handle_turn("CA2", "can you repeat that"))
    assert plan.questions[0].text in repeated.reply
    assert len(orch.get_state("CA2").answers) == 1

    run(orch.handle_turn("CA2", LONG_ANSWER))
    skipped = run(orch.handle_turn("CA2", "I don't know"))
    assert orch.get_state("CA2").answers[1].skipped is True
    assert plan.questions[2].text in skipped.reply

    stopped = run(orch.handle_turn("CA2", "let's stop the interview"))
    assert stopped.finished


def test_turn_limit_closes_interview():
    orch, _ = make(max_turns=2)
    run(orch.handle_turn("CA3", "ready"))
    run(orch.handle_turn("CA3", LONG_ANSWER))
    assert run(orch.handle_turn("CA3", LONG_ANSWER)).finished


def test_llm_text_is_cleaned_and_used():
    llm = StubLLM()
    orch, _ = make(llm)
    result = run(orch.handle_turn("CA4", "ready"))
    assert result.reply == "Great. Next question please?"
    system, messages = llm.calls[0]
    assert "CURRENT TASK" in system and messages[-1]["role"] == "user"


def test_llm_failure_falls_back_to_plain_question():
    orch, plan = make(BrokenLLM())
    result = run(orch.handle_turn("CA5", "ready"))
    assert plan.questions[0].text in result.reply


def test_end_call_keeps_state_for_evaluation():
    orch, _ = make()
    run(orch.handle_turn("CA6", "ready"))
    orch.end_call("CA6")
    assert orch.get_state("CA6") is not None
    assert "CA6" in orch.finished_states


def test_clean_for_speech_limits_length():
    text = "word " * 200
    assert len(clean_for_speech(text, 30).split()) <= 30
