from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.schemas import EducationLevel, QuickScoreResult
from app.services.ai_engine import JobCriteria, score_resume
from app.services.parser import ResumeParseError, parse_resume
from app.utils.helpers import UploadValidationError, delete_file, save_upload

router = APIRouter(tags=["scoring"])


@router.post("/score", response_model=QuickScoreResult)
async def quick_score(
    file: UploadFile = File(...),
    job_desc: str = Form(..., min_length=1),
    required_skills: str | None = Form(None, description="Comma-separated"),
    min_experience_years: float | None = Form(None, ge=0, le=50),
    education_level: EducationLevel | None = Form(None),
):
    """Score a single resume against an ad-hoc job description without storing anything."""
    try:
        stored = await save_upload(file)
    except UploadValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    criteria = JobCriteria(
        description=job_desc,
        required_skills=[s for s in (required_skills or "").split(",") if s.strip()],
        min_experience_years=min_experience_years,
        education_level=education_level,
    )
    try:
        parsed = await run_in_threadpool(parse_resume, stored.path)
        result = await run_in_threadpool(score_resume, parsed, criteria)
    except ResumeParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    finally:
        delete_file(stored.path)

    return QuickScoreResult(
        name=parsed.name,
        email=parsed.email,
        phone=parsed.phone,
        skills=parsed.skills,
        experience_years=parsed.experience_years,
        education_level=parsed.education_level,
        **result.__dict__,
    )
