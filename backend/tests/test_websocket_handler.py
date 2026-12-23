from fastapi.testclient import TestClient

from app.main import app
from app.telephony.call_events import EventType, parse_event
from app.telephony.call_manager import CallStatus, get_call_manager

client = TestClient(app)


def test_parse_prompt_event():
    event = parse_event({"type": "prompt", "voicePrompt": "Hi there", "lang": "en-US", "last": True})
    assert event.type == EventType.PROMPT
    assert event.text == "Hi there"


def test_unknown_event_is_safe():
    assert parse_event({"type": "something-new"}).type == EventType.UNKNOWN


def test_call_flow_over_websocket():
    with client.websocket_connect("/telephony/ws") as ws:
        ws.send_json({"type": "setup", "callSid": "CA_WS_1", "from": "+15195550123", "to": "+10000000000"})
        ws.send_json({"type": "prompt", "voicePrompt": "Hello", "lang": "en-US", "last": True})
        reply = ws.receive_json()
        assert reply["type"] == "text"
        assert reply["last"] is True
        assert "Hello" in reply["token"]
        ws.send_json({"type": "interrupt", "utteranceUntilInterrupt": "You said"})

    session = get_call_manager().get("CA_WS_1")
    assert session.status == CallStatus.COMPLETED
    assert len(session.turns) == 2
    assert session.interruptions == 1
    assert session.caller_masked == "***0123"
