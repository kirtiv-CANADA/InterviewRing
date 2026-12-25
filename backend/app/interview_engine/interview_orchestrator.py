"""Controls the whole interview: one `handle_turn` call per caller utterance.

Flow: INTRO (ready?) -> questions, each with at most one follow-up -> CLOSING.
The orchestrator decides WHAT to do (rules + state machine); the agent decides
how to SAY it (LLM, with a plain-text fallback).
"""
import logging
from collections.abc import Callable
from dataclasses import dataclass

from app.config import get_settings
from app.integrations.llm_client import get_llm_client
from app.interview_engine import prompts, tools
from app.interview_engine.follow_up_generator import FALLBACK_FOLLOW_UPS, follow_up_reason
from app.interview_engine.interview_agent import InterviewAgent
from app.interview_engine.interview_state import InterviewState, Phase
from app.interview_engine.question_selector import Intent, classify_caller_input, select_next_question
from app.job_intelligence.plan_models import InterviewPlan
from app.job_intelligence.plan_store import get_active_plan

logger = logging.getLogger(__name__)

ACKNOWLEDGEMENTS = ["Thank you.", "Got it.", "Okay, thanks.", "I see.", "Alright."]
CLOSING_TEXT = (
    "Thank you, that is the end of our interview. Your feedback report will be "
    "ready on the InterviewRing dashboard. Good luck!"
)
ALREADY_DONE_TEXT = "Our interview is already complete. You can hang up now. Good luck!"
GREETING_REPEAT_TEXT = "Of course. I am your interviewer today. Are you ready to begin?"


@dataclass
class TurnResult:
    reply: str
    finished: bool
    phase: Phase


class InterviewOrchestrator:
    def __init__(
        self,
        agent: InterviewAgent,
        plan_provider: Callable[[], InterviewPlan],
        max_caller_turns: int = 40,
    ) -> None:
        self._agent = agent
        self._plan_provider = plan_provider
        self._max_caller_turns = max_caller_turns
        self._states: dict[str, InterviewState] = {}
        self.finished_states: dict[str, InterviewState] = {}  # read by the evaluation module

    # ---- lifecycle -------------------------------------------------------
    def start(self, call_sid: str) -> InterviewState:
        state = self._states.get(call_sid)
        if state is None:
            state = InterviewState(call_sid=call_sid, plan=self._plan_provider())
            self._states[call_sid] = state
            logger.info("interview started call_sid=%s role=%s level=%s",
                        call_sid, state.plan.role_title, state.plan.level)
        return state

    def get_state(self, call_sid: str) -> InterviewState | None:
        return self._states.get(call_sid) or self.finished_states.get(call_sid)

    def end_call(self, call_sid: str) -> None:
        """Called when the phone call ends (even if the interview was not finished)."""
        state = self._states.pop(call_sid, None)
        if state is not None:
            self.finished_states[call_sid] = state

    # ---- helpers -----------------------------------------------------------
    async def _speak(self, state: InterviewState, instruction: str, fallback: str) -> str:
        reply = await self._agent.say(state, instruction, fallback)
        state.add_transcript("agent", reply)
        return reply

    async def _close(self, state: InterviewState) -> TurnResult:
        state.transition(Phase.CLOSING)
        summary = tools.finish_interview(state)
        logger.info("interview finished %s", summary)
        reply = await self._speak(state, prompts.closing(), CLOSING_TEXT)
        state.transition(Phase.COMPLETED)
        return TurnResult(reply, True, state.phase)

    async def _ask_next(self, state: InterviewState, first: bool = False) -> TurnResult:
        question = select_next_question(state)
        if question is None:
            return await self._close(state)
        state.transition(Phase.QUESTIONING)
        if first:
            instruction = prompts.begin(question.text)
            fallback = f"Great, let's get started. {question.text}"
        else:
            instruction = prompts.ack_and_ask(question.text)
            ack = ACKNOWLEDGEMENTS[state.question_index % len(ACKNOWLEDGEMENTS)]
            fallback = f"{ack} {question.text}"
        reply = await self._speak(state, instruction, fallback)
        return TurnResult(reply, False, state.phase)

    # ---- main entry point --------------------------------------------------
    async def handle_turn(self, call_sid: str, caller_text: str) -> TurnResult:
        state = self._states.get(call_sid) or self.start(call_sid)
        state.caller_turns += 1
        state.add_transcript("caller", caller_text)

        if state.phase == Phase.COMPLETED:
            reply = await self._speak(state, prompts.already_complete(), ALREADY_DONE_TEXT)
            return TurnResult(reply, True, state.phase)

        if state.caller_turns > self._max_caller_turns:
            logger.warning("turn limit reached call_sid=%s", call_sid)
            return await self._close(state)

        intent = classify_caller_input(caller_text)
        if intent == Intent.STOP:
            return await self._close(state)

        if state.phase == Phase.INTRO:
            if intent == Intent.REPEAT:
                reply = await self._speak(state, prompts.repeat_greeting(), GREETING_REPEAT_TEXT)
                return TurnResult(reply, False, state.phase)
            return await self._ask_next(state, first=True)

        if intent == Intent.REPEAT:
            record = state.current_answer
            if state.phase == Phase.FOLLOW_UP and record and record.follow_up_question:
                text = record.follow_up_question
            else:
                text = state.current_question.text if state.current_question else ""
            reply = await self._speak(state, prompts.repeat(text), text)
            return TurnResult(reply, False, state.phase)

        if state.phase == Phase.FOLLOW_UP:
            tools.save_follow_up_answer(state, caller_text)
            return await self._ask_next(state)

        # Phase.QUESTIONING: the caller is answering the current question
        if intent == Intent.SKIP:
            tools.save_answer(state, caller_text, skipped=True)
            return await self._ask_next(state)

        tools.save_answer(state, caller_text)
        question = state.current_question
        reason = follow_up_reason(question, caller_text) if question else None
        if reason:
            state.transition(Phase.FOLLOW_UP)
            reply = await self._speak(
                state, prompts.follow_up(question.text, reason), FALLBACK_FOLLOW_UPS[reason]
            )
            tools.save_follow_up(state, reply)
            return TurnResult(reply, False, state.phase)
        return await self._ask_next(state)


_orchestrator: InterviewOrchestrator | None = None


def get_orchestrator() -> InterviewOrchestrator:
    """Shared orchestrator for the running app (built once from settings)."""
    global _orchestrator
    if _orchestrator is None:
        settings = get_settings()
        agent = InterviewAgent(get_llm_client(settings))
        _orchestrator = InterviewOrchestrator(agent, get_active_plan, settings.max_caller_turns)
    return _orchestrator
