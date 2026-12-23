"""Tracks the lifecycle of every interview call.

Responsibility: start, update and end calls; keep the transcript in memory.
Module 6 will move live state into Redis and finished calls into PostgreSQL.
Only the last 4 digits of a phone number are stored (privacy).
"""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

logger = logging.getLogger(__name__)


class CallStatus(str, Enum):
    RINGING = "ringing"
    ACTIVE = "active"
    COMPLETED = "completed"


@dataclass
class Turn:
    role: str  # "caller" or "agent"
    text: str
    at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CallSession:
    call_sid: str
    caller_masked: str
    status: CallStatus = CallStatus.RINGING
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: datetime | None = None
    turns: list[Turn] = field(default_factory=list)
    interruptions: int = 0


def mask_phone(number: str) -> str:
    return f"***{number[-4:]}" if number else ""


class CallManager:
    def __init__(self) -> None:
        self._sessions: dict[str, CallSession] = {}

    def start_call(self, call_sid: str, from_number: str = "") -> CallSession:
        session = self._sessions.get(call_sid)
        if session is None:
            session = CallSession(call_sid=call_sid, caller_masked=mask_phone(from_number))
            self._sessions[call_sid] = session
            logger.info("call started call_sid=%s caller=%s", call_sid, session.caller_masked)
        return session

    def activate(self, call_sid: str) -> CallSession | None:
        session = self._sessions.get(call_sid)
        if session:
            session.status = CallStatus.ACTIVE
        return session

    def get(self, call_sid: str) -> CallSession | None:
        return self._sessions.get(call_sid)

    def add_turn(self, call_sid: str, role: str, text: str) -> None:
        session = self._sessions.get(call_sid)
        if session:
            session.turns.append(Turn(role=role, text=text))

    def record_interruption(self, call_sid: str) -> None:
        session = self._sessions.get(call_sid)
        if session:
            session.interruptions += 1

    def end_call(self, call_sid: str) -> CallSession | None:
        session = self._sessions.get(call_sid)
        if session and session.status != CallStatus.COMPLETED:
            session.status = CallStatus.COMPLETED
            session.ended_at = datetime.now(timezone.utc)
            logger.info(
                "call ended call_sid=%s turns=%d interruptions=%d",
                call_sid, len(session.turns), session.interruptions,
            )
        return session

    @property
    def active_count(self) -> int:
        return sum(1 for s in self._sessions.values() if s.status != CallStatus.COMPLETED)


_call_manager = CallManager()


def get_call_manager() -> CallManager:
    return _call_manager
