import csv
import io
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import Candidate, CandidateStatus
from app.routes.jobs import get_job_or_404
from app.schemas import (
    BulkDelete,
    BulkStatusUpdate,
    CandidateDetail,
    CandidateSummary,
    CandidateUpdate,
)
from app.services.skills import normalize_skill
from app.utils.helpers import delete_file

router = APIRouter(tags=["candidates"])

SortKey = Literal[
    "score", "-score", "name", "-name", "experience", "-experience", "created_at", "-created_at"
]
_SORT_COLUMNS = {
    "score": Candidate.score,
    "name": Candidate.name,
    "experience": Candidate.experience_years,
    "created_at": Candidate.created_at,
}


def _get_candidate_or_404(db: Session, candidate_id: int) -> Candidate:
    candidate = db.get(Candidate, candidate_id)
    if candidate is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidate not found")
    return candidate


def _filtered_candidates(
    db: Session,
    job_id: int,
    search: str | None,
    status_filter: CandidateStatus | None,
    skills: str | None,
    min_score: float | None,
    min_experience: float | None,
    match_level: str | None,
    sort: SortKey,
) -> list[Candidate]:
    stmt = select(Candidate).where(Candidate.job_id == job_id)
    if status_filter:
        stmt = stmt.where(Candidate.status == status_filter)
    if min_score is not None:
        stmt = stmt.where(Candidate.score >= min_score)
    if min_experience is not None:
        stmt = stmt.where(Candidate.experience_years >= min_experience)
    if match_level:
        stmt = stmt.where(Candidate.match_level == match_level)
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Candidate.name.ilike(like),
                Candidate.email.ilike(like),
                Candidate.filename.ilike(like),
                Candidate.resume_text.ilike(like),
            )
        )

    column = _SORT_COLUMNS[sort.lstrip("-")]
    order = column.desc() if sort.startswith("-") else column.asc()
    candidates = list(db.scalars(stmt.order_by(order.nulls_last(), Candidate.id)).all())

    # JSON-array containment differs across databases, so filter skills in Python.
    if skills:
        wanted = {normalize_skill(s) for s in skills.split(",") if s.strip()}
        candidates = [c for c in candidates if wanted.issubset(set(c.skills or []))]
    return candidates


@router.get("/jobs/{job_id}/candidates", response_model=list[CandidateSummary])
def list_candidates(
    job_id: int,
    search: str | None = Query(None, max_length=200),
    status_filter: CandidateStatus | None = Query(None, alias="status"),
    skills: str | None = Query(None, description="Comma-separated; all must be present"),
    min_score: float | None = Query(None, ge=0, le=100),
    min_experience: float | None = Query(None, ge=0),
    match_level: Literal["Strong", "Moderate", "Weak"] | None = None,
    sort: SortKey = "-score",
    db: Session = Depends(get_db),
):
    get_job_or_404(db, job_id)
    return _filtered_candidates(
        db, job_id, search, status_filter, skills, min_score, min_experience, match_level, sort
    )


@router.get("/jobs/{job_id}/candidates/export")
def export_candidates(
    job_id: int,
    search: str | None = Query(None, max_length=200),
    status_filter: CandidateStatus | None = Query(None, alias="status"),
    skills: str | None = None,
    min_score: float | None = Query(None, ge=0, le=100),
    min_experience: float | None = Query(None, ge=0),
    match_level: Literal["Strong", "Moderate", "Weak"] | None = None,
    ids: str | None = Query(None, description="Comma-separated candidate ids to export"),
    sort: SortKey = "-score",
    db: Session = Depends(get_db),
):
    job = get_job_or_404(db, job_id)
    candidates = _filtered_candidates(
        db, job_id, search, status_filter, skills, min_score, min_experience, match_level, sort
    )
    if ids:
        wanted = {int(i) for i in ids.split(",") if i.strip().isdigit()}
        candidates = [c for c in candidates if c.id in wanted]

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "rank", "name", "email", "phone", "score", "match_level", "status",
        "experience_years", "education_level", "matched_skills", "missing_skills", "filename",
    ])
    for rank, c in enumerate(candidates, start=1):
        writer.writerow([
            rank, _csv_safe(c.name), _csv_safe(c.email), _csv_safe(c.phone), c.score,
            c.match_level, c.status, c.experience_years, c.education_level,
            "; ".join(c.matched_skills or []), "; ".join(c.missing_skills or []),
            _csv_safe(c.filename),
        ])
    safe_title = "".join(ch if ch.isalnum() else "_" for ch in job.title)[:50] or "job"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{safe_title}_candidates.csv"'},
    )


def _csv_safe(value: str | None) -> str:
    """Neutralise spreadsheet formula injection from resume-derived fields."""
    if not value:
        return ""
    return "'" + value if value[0] in "=+-@\t\r" else value


@router.get("/candidates/{candidate_id}", response_model=CandidateDetail)
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    return _get_candidate_or_404(db, candidate_id)


@router.get("/candidates/{candidate_id}/resume")
def download_resume(candidate_id: int, db: Session = Depends(get_db)):
    candidate = _get_candidate_or_404(db, candidate_id)
    path = Path(candidate.stored_path)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume file is no longer available")
    return FileResponse(path, filename=candidate.filename)


@router.patch("/candidates/{candidate_id}", response_model=CandidateSummary)
def update_candidate(candidate_id: int, payload: CandidateUpdate, db: Session = Depends(get_db)):
    candidate = _get_candidate_or_404(db, candidate_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if key == "status" and value is None:
            continue
        setattr(candidate, key, value)
    db.commit()
    db.refresh(candidate)
    return candidate


@router.post("/candidates/bulk-status")
def bulk_status(payload: BulkStatusUpdate, db: Session = Depends(get_db)):
    result = db.execute(
        update(Candidate).where(Candidate.id.in_(payload.ids)).values(status=payload.status)
    )
    db.commit()
    return {"updated": result.rowcount}


@router.post("/candidates/bulk-delete")
def bulk_delete(payload: BulkDelete, db: Session = Depends(get_db)):
    candidates = db.scalars(select(Candidate).where(Candidate.id.in_(payload.ids))).all()
    paths = [c.stored_path for c in candidates]
    for c in candidates:
        db.delete(c)
    db.commit()
    for p in paths:
        delete_file(p)
    return {"deleted": len(paths)}


@router.delete("/candidates/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(candidate_id: int, db: Session = Depends(get_db)):
    candidate = _get_candidate_or_404(db, candidate_id)
    path = candidate.stored_path
    db.delete(candidate)
    db.commit()
    delete_file(path)
