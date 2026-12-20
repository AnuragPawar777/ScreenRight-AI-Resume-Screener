from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import Candidate, CandidateStatus, Job
from app.schemas import JobCreate, JobOut, JobUpdate
from app.services.screening import criteria_for, rescore_job
from app.utils.helpers import delete_file

router = APIRouter(prefix="/jobs", tags=["jobs"])

_SHORTLISTED = (
    CandidateStatus.SHORTLISTED,
    CandidateStatus.INTERVIEWING,
    CandidateStatus.HIRED,
)


def get_job_or_404(db: Session, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job


def _stats(db: Session, job_ids: list[int]) -> dict[int, tuple[int, int, float | None]]:
    if not job_ids:
        return {}
    rows = db.execute(
        select(
            Candidate.job_id,
            func.count(Candidate.id),
            func.sum(case((Candidate.status.in_(_SHORTLISTED), 1), else_=0)),
            func.avg(Candidate.score),
        )
        .where(Candidate.job_id.in_(job_ids))
        .group_by(Candidate.job_id)
    ).all()
    return {r[0]: (r[1], int(r[2] or 0), r[3]) for r in rows}


def to_job_out(job: Job, stats: tuple[int, int, float | None] | None = None) -> JobOut:
    count, shortlisted, avg = stats or (0, 0, None)
    out = JobOut.model_validate(job)
    out.effective_skills = criteria_for(job).effective_skills()
    out.candidate_count = count
    out.shortlisted_count = shortlisted
    out.avg_score = None if avg is None else round(avg, 2)
    return out


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    job = Job(**data)
    db.add(job)
    db.commit()
    db.refresh(job)
    return to_job_out(job)


@router.get("", response_model=list[JobOut])
def list_jobs(db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job).order_by(Job.created_at.desc())).all()
    stats = _stats(db, [j.id for j in jobs])
    return [to_job_out(j, stats.get(j.id)) for j in jobs]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = get_job_or_404(db, job_id)
    return to_job_out(job, _stats(db, [job.id]).get(job.id))


@router.patch("/{job_id}", response_model=JobOut)
async def update_job(job_id: int, payload: JobUpdate, db: Session = Depends(get_db)):
    job = get_job_or_404(db, job_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(job, key, value)
    db.commit()
    scoring_fields = {"title", "description", "required_skills", "min_experience_years",
                      "education_level", "weights"}
    if scoring_fields & changes.keys():
        await run_in_threadpool(rescore_job, db, job)
    return to_job_out(job, _stats(db, [job.id]).get(job.id))


@router.post("/{job_id}/rescore", response_model=JobOut)
async def rescore(job_id: int, db: Session = Depends(get_db)):
    job = get_job_or_404(db, job_id)
    await run_in_threadpool(rescore_job, db, job)
    return to_job_out(job, _stats(db, [job.id]).get(job.id))


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = get_job_or_404(db, job_id)
    paths = [c.stored_path for c in job.candidates]
    db.delete(job)
    db.commit()
    for p in paths:
        delete_file(p)
