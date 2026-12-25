"""Job description endpoints: paste text or upload a file, get an interview plan."""
from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.dependencies import SettingsDep
from app.job_intelligence.interview_plan_builder import build_plan_from_text
from app.job_intelligence.job_parser import JobTextError, MAX_UPLOAD_BYTES, decode_upload
from app.job_intelligence.plan_store import get_active_plan, set_active_plan

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobTextRequest(BaseModel):
    job_text: str = Field(min_length=1, max_length=50_000)


@router.post("/plan")
def create_plan(body: JobTextRequest, settings: SettingsDep) -> dict:
    try:
        plan = build_plan_from_text(body.job_text, settings.interview_question_count)
    except JobTextError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    set_active_plan(plan)
    return plan.to_dict()


@router.post("/plan-from-file")
async def create_plan_from_file(file: UploadFile, settings: SettingsDep) -> dict:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        text = decode_upload(data, file.filename or "")
        plan = build_plan_from_text(text, settings.interview_question_count)
    except JobTextError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    set_active_plan(plan)
    return plan.to_dict()


@router.get("/active-plan")
def active_plan() -> dict:
    return get_active_plan().to_dict()
