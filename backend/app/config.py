"""Application settings loaded from environment variables (.env).

Responsibility: one validated place for every configuration value.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "InterviewRing"
    environment: str = "development"
    # Public HTTPS URL that Twilio can reach (ngrok URL in development).
    public_base_url: str = "http://localhost:8000"

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""
    validate_twilio_signature: bool = True

    welcome_greeting: str = (
        "Hello, welcome to InterviewRing. I am your interviewer today. "
        "Are you ready to begin?"
    )
    relay_language: str = "en-US"

    # LLM: "none" (fallback questions only), "anthropic" or "gemini"
    llm_provider: str = "none"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 8.0

    interview_question_count: int = 6
    max_caller_turns: int = 40

    database_url: str = "postgresql://interviewring:interviewring@db:5432/interviewring"
    redis_url: str = "redis://redis:6379/0"

    @property
    def relay_ws_url(self) -> str:
        """WebSocket URL Twilio Conversation Relay connects to."""
        base = self.public_base_url.rstrip("/")
        if base.startswith("https://"):
            base = "wss://" + base[len("https://"):]
        elif base.startswith("http://"):
            base = "ws://" + base[len("http://"):]
        return f"{base}/telephony/ws"


@lru_cache
def get_settings() -> Settings:
    return Settings()
