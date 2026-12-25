"""Turns an instruction into natural spoken words using the LLM.

Responsibility: build the model request, clean the answer for speech, and
NEVER leave the caller in silence: if the LLM is missing, slow or fails, the
plain fallback text is used and the interview continues.
"""
import logging
import re
import time

from app.integrations.llm_client import LLMClient
from app.interview_engine import prompts
from app.interview_engine.interview_state import InterviewState

logger = logging.getLogger(__name__)

_MARKDOWN = re.compile(r"[*_`#>]+")
HISTORY_TURNS = 8


def clean_for_speech(text: str, max_words: int = 70) -> str:
    text = _MARKDOWN.sub("", text)
    text = re.sub(r"\s+", " ", text).strip().strip('"')
    words = text.split()
    if len(words) > max_words:
        text = " ".join(words[:max_words])
        cut = max(text.rfind("."), text.rfind("?"), text.rfind("!"))
        if cut > len(text) // 2:
            text = text[: cut + 1]
    return text


class InterviewAgent:
    def __init__(self, llm: LLMClient | None, max_words: int = 70) -> None:
        self._llm = llm
        self._max_words = max_words

    @staticmethod
    def _messages(transcript: list[tuple[str, str]]) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        for role, text in transcript[-HISTORY_TURNS:]:
            api_role = "user" if role == "caller" else "assistant"
            if messages and messages[-1]["role"] == api_role:
                messages[-1]["content"] += " " + text
            else:
                messages.append({"role": api_role, "content": text})
        while messages and messages[0]["role"] != "user":
            messages.pop(0)
        if not messages or messages[-1]["role"] != "user":
            messages.append({"role": "user", "content": "(The call has just connected.)"})
        return messages

    async def say(self, state: InterviewState, instruction: str, fallback: str) -> str:
        if self._llm is None:
            return fallback
        started = time.perf_counter()
        try:
            raw = await self._llm.generate(
                system=prompts.build_system_prompt(state.plan, instruction),
                messages=self._messages(state.transcript),
                max_tokens=200,
            )
        except Exception as error:  # LLMError, timeouts, anything unexpected
            logger.warning("LLM failed, using fallback text: %s", error)
            return fallback
        reply = clean_for_speech(raw, self._max_words)
        logger.info("llm reply in %.0f ms", (time.perf_counter() - started) * 1000)
        return reply or fallback
