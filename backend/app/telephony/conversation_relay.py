"""Builds the TwiML that connects an incoming call to Conversation Relay.

Twilio handles speech-to-text, text-to-speech and turn-taking. Our server only
receives text over a WebSocket and replies with text.
"""
from xml.sax.saxutils import quoteattr


def build_twiml(
    ws_url: str,
    welcome_greeting: str,
    language: str = "en-US",
    call_sid: str = "",
) -> str:
    """Return TwiML XML that starts a Conversation Relay session."""
    parameter = (
        f'<Parameter name="callSid" value={quoteattr(call_sid)} />' if call_sid else ""
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response><Connect>"
        f"<ConversationRelay url={quoteattr(ws_url)} "
        f"welcomeGreeting={quoteattr(welcome_greeting)} "
        f"language={quoteattr(language)} "
        'interruptible="true" dtmfDetection="true">'
        f"{parameter}"
        "</ConversationRelay>"
        "</Connect></Response>"
    )
