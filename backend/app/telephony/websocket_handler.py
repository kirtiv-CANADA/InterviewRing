"""Real-time WebSocket endpoint used by Twilio Conversation Relay.

Flow per call:
  setup     -> register the call and start the interview
  prompt    -> caller finished a sentence; the interview engine replies
  interrupt -> caller spoke over the agent; we note it
  dtmf      -> keypad digit pressed
  error     -> Twilio reported a problem
Closing the socket ends the call record.
"""
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.dependencies import CallManagerDep, OrchestratorDep
from app.telephony.call_events import EventType, parse_event, text_message

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telephony", tags=["telephony"])


@router.websocket("/ws")
async def relay_socket(
    websocket: WebSocket, orchestrator: OrchestratorDep, calls: CallManagerDep
) -> None:
    await websocket.accept()
    call_sid = ""

    try:
        while True:
            message = await websocket.receive_json()
            event = parse_event(message)

            if event.type == EventType.SETUP:
                call_sid = event.call_sid
                calls.start_call(call_sid, event.from_number)
                calls.activate(call_sid)
                orchestrator.start(call_sid)

            elif event.type == EventType.PROMPT:
                if not call_sid:
                    logger.warning("prompt received before setup; ignored")
                    continue
                if not event.is_last or not event.text.strip():
                    continue
                calls.add_turn(call_sid, "caller", event.text)
                result = await orchestrator.handle_turn(call_sid, event.text)
                calls.add_turn(call_sid, "agent", result.reply)
                await websocket.send_json(text_message(result.reply, last=True))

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
            orchestrator.end_call(call_sid)
