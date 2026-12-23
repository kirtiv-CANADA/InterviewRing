"""Message formats exchanged with Twilio Conversation Relay over WebSocket.

Incoming (Twilio -> us): setup, prompt, interrupt, dtmf, error
Outgoing (us -> Twilio): text, end
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventType(str, Enum):
    SETUP = "setup"
    PROMPT = "prompt"
    INTERRUPT = "interrupt"
    DTMF = "dtmf"
    ERROR = "error"
    UNKNOWN = "unknown"


@dataclass
class CallEvent:
    type: EventType
    call_sid: str = ""
    from_number: str = ""
    to_number: str = ""
    text: str = ""            # caller speech (prompt) or error description
    language: str = ""
    is_last: bool = True      # prompt: final transcript for this utterance
    digit: str = ""
    heard_before_interrupt: str = ""  # interrupt: what the caller heard
    raw: dict[str, Any] = field(default_factory=dict)


def parse_event(message: dict[str, Any]) -> CallEvent:
    """Convert a raw Twilio JSON message into a CallEvent."""
    raw_type = message.get("type", "")
    try:
        event_type = EventType(raw_type)
    except ValueError:
        return CallEvent(type=EventType.UNKNOWN, raw=message)

    return CallEvent(
        type=event_type,
        call_sid=message.get("callSid", ""),
        from_number=message.get("from", ""),
        to_number=message.get("to", ""),
        text=message.get("voicePrompt") or message.get("description", ""),
        language=message.get("lang", ""),
        is_last=bool(message.get("last", True)),
        digit=message.get("digit", ""),
        heard_before_interrupt=message.get("utteranceUntilInterrupt", ""),
        raw=message,
    )


def text_message(token: str, last: bool = True) -> dict[str, Any]:
    """Tell Twilio what to speak to the caller."""
    return {"type": "text", "token": token, "last": last}


def end_message(handoff_data: str = "") -> dict[str, Any]:
    """Tell Twilio to end the Conversation Relay session (and hang up)."""
    message: dict[str, Any] = {"type": "end"}
    if handoff_data:
        message["handoffData"] = handoff_data
    return message
