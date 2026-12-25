"""Shared dependencies injected into routes (FastAPI dependency injection)."""
from typing import Annotated

from fastapi import Depends

from app.config import Settings, get_settings
from app.interview_engine.interview_orchestrator import InterviewOrchestrator, get_orchestrator
from app.telephony.call_manager import CallManager, get_call_manager

SettingsDep = Annotated[Settings, Depends(get_settings)]
CallManagerDep = Annotated[CallManager, Depends(get_call_manager)]
OrchestratorDep = Annotated[InterviewOrchestrator, Depends(get_orchestrator)]
