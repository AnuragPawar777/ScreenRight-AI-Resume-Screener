from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import Candidate
from app.routes.jobs import get_job_or_404
from app.schemas import CandidateSummary, UploadError, UploadResult
from app.services.ai_engine import JobCriteria, ScoreResult, score_resume
from app.services.parser import ParsedResume, ResumeParseError, parse_resume
from app.services.screening import apply_score, criteria_for
from app.utils.helpers import UploadValidationError, delete_file, save_upload

router = APIRouter(tags=["upload"])

MAX_FILES_PER_REQUEST = 50


def _analyze(path: str, criteria: JobCriteria) -> tuple[ParsedResume, ScoreResult]:
    parsed = parse_resume(path)
    return parsed, score_resume(parsed, criteria)


@router.post("/jobs/{job_id}/resumes", response_model=UploadResult)
async def upload_resumes(
    job_id: int,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Upload one or more resumes (PDF/DOCX/TXT); each is parsed, scored
    against the job and stored as a candidate. Failures are reported per file."""
    job = get_job_or_404(db, job_id)
    if len(files) > MAX_FILES_PER_REQUEST:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"At most {MAX_FILES_PER_REQUEST} files per request",
        )

    criteria = criteria_for(job)
    existing_hashes = set(
        db.scalars(select(Candidate.file_hash).where(Candidate.job_id == job_id)).all()
    )
    created: list[Candidate] = []
    errors: list[UploadError] = []

    for file in files:
        display = file.filename or "resume"
        try:
            stored = await save_upload(file)
        except UploadValidationError as exc:
            errors.append(UploadError(filename=display, error=str(exc)))
            continue

        if stored.sha256 in existing_hashes:
            delete_file(stored.path)
            errors.append(
                UploadError(filename=stored.original_name, error="Duplicate resume for this job")
            )
            continue

        try:
            parsed, result = await run_in_threadpool(_analyze, str(stored.path), criteria)
        except ResumeParseError as exc:
            delete_file(stored.path)
            errors.append(UploadError(filename=stored.original_name, error=str(exc)))
            continue

        candidate = Candidate(
            job_id=job.id,
            name=parsed.name,
            email=parsed.email,
            phone=parsed.phone,
            filename=stored.original_name,
            stored_path=str(stored.path),
            file_hash=stored.sha256,
            resume_text=parsed.text,
            skills=parsed.skills,
            experience_years=parsed.experience_years,
            education_level=parsed.education_level,
        )
        apply_score(candidate, result)
        db.add(candidate)
        existing_hashes.add(stored.sha256)
        created.append(candidate)

    try:
        db.commit()
    except Exception:
        db.rollback()
        for c in created:
            delete_file(c.stored_path)
        raise

    return UploadResult(
        created=[CandidateSummary.model_validate(c) for c in created],
        errors=errors,
    )
