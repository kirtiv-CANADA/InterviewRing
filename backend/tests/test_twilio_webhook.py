from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator

from app.config import Settings, get_settings
from app.main import app
from app.telephony.call_manager import get_call_manager

URL = "https://example.com/telephony/incoming-call"
FORM = {"CallSid": "CA_TEST_1", "From": "+15195550123"}


def make_client(validate: bool) -> TestClient:
    settings = Settings(
        public_base_url="https://example.com",
        twilio_auth_token="test-token",
        validate_twilio_signature=validate,
    )
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_incoming_call_returns_conversation_relay_twiml():
    response = make_client(validate=False).post("/telephony/incoming-call", data=FORM)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/xml")
    assert "<ConversationRelay" in response.text
    assert "wss://example.com/telephony/ws" in response.text
    assert get_call_manager().get("CA_TEST_1") is not None


def test_invalid_signature_is_rejected():
    response = make_client(validate=True).post(
        "/telephony/incoming-call", data=FORM, headers={"X-Twilio-Signature": "bad"}
    )
    assert response.status_code == 403


def test_valid_signature_is_accepted():
    signature = RequestValidator("test-token").compute_signature(URL, FORM)
    response = make_client(validate=True).post(
        "/telephony/incoming-call", data=FORM, headers={"X-Twilio-Signature": signature}
    )
    assert response.status_code == 200
