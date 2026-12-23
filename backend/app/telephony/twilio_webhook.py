"""Incoming-call webhook.

Twilio calls POST /telephony/incoming-call when someone dials our number.
We verify the request really came from Twilio, register the call and answer
with TwiML that connects the caller to Conversation Relay.
"""
import logging

from fastapi import APIRouter, HTTPException, Request, Response
from twilio.request_validator import RequestValidator

from app.config import Settings
from app.dependencies import CallManagerDep, SettingsDep
from app.telephony.conversation_relay import build_twiml

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telephony", tags=["telephony"])


def is_valid_twilio_request(
    settings: Settings, url: str, params: dict[str, str], signature: str
) -> bool:
    if not settings.validate_twilio_signature:
        return True
    if not settings.twilio_auth_token:
        return False
    validator = RequestValidator(settings.twilio_auth_token)
    return validator.validate(url, params, signature)


@router.post("/incoming-call")
async def incoming_call(
    request: Request, settings: SettingsDep, calls: CallManagerDep
) -> Response:
    form = await request.form()
    params = {key: str(value) for key, value in form.items()}
    signature = request.headers.get("X-Twilio-Signature", "")

    # Twilio signs the exact public URL it called, so rebuild it from our settings.
    public_url = f"{settings.public_base_url.rstrip('/')}{request.url.path}"
    if not is_valid_twilio_request(settings, public_url, params, signature):
        logger.warning("rejected request with invalid Twilio signature")
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")

    call_sid = params.get("CallSid", "")
    calls.start_call(call_sid, params.get("From", ""))

    twiml = build_twiml(
        ws_url=settings.relay_ws_url,
        welcome_greeting=settings.welcome_greeting,
        language=settings.relay_language,
        call_sid=call_sid,
    )
    return Response(content=twiml, media_type="text/xml")
