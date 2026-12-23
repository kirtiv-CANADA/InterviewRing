"""Real-time WebSocket endpoint used by Twilio Conversation Relay.

Flow per call:
  setup     -> register the call
  prompt    -> caller finished a sentence; we reply with text
  interrupt -> caller spoke over the agent; we note it
  dtmf      -> keypad digit pressed
  error     -> Twilio reported a problem
Closing the socket ends the call record.
"""
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.telephony.call_events import EventType, parse_event, text_message
from app.telephony.call_manager import CallManager, get_call_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telephony", tags=["telephony"])


async def generate_reply(call_sid: str, caller_text: str) -> str:
    """Placeholder reply. Module 3 replaces this with the AI interview engine."""
    return f"You said: {caller_text}. The interview engine is not connected yet."


@router.websocket("/ws")
async def relay_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    calls: CallManager = get_call_manager()
    call_sid = ""

    try:
        while True:
            message = await websocket.receive_json()
            event = parse_event(message)

            if event.type == EventType.SETUP:
                call_sid = event.call_sid
                calls.start_call(call_sid, event.from_number)
                calls.activate(call_sid)

            elif event.type == EventType.PROMPT:
                if not event.is_last or not event.text.strip():
                    continue
                calls.add_turn(call_sid, "caller", event.text)
                reply = await generate_reply(call_sid, event.text)
                calls.add_turn(call_sid, "agent", reply)
                await websocket.send_json(text_message(reply, last=True))

            elif event.type == EventType.INTERRUPT:
                calls.record_interruption(call_sid)

            elif event.type == EventType.DTMF:
                logger.info("dtmf digit received call_sid=%s", call_sid)

            elif event.type == EventType.ERROR:
                logger.error("relay error call_sid=%s detail=%s", call_sid, event.text)

            else:
                logger.warning("unknown event ignored: %s", event.raw)

    except WebSocketDisconnect:
        pass
    finally:
        if call_sid:
            calls.end_call(call_sid)
