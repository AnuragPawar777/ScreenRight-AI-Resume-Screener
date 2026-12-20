from collections import Counter

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import Candidate, CandidateStatus, Job
from app.routes.jobs import get_job_or_404

router = APIRouter(prefix="/analytics", tags=["analytics"])

_FUNNEL = [
    ("Applied", set(CandidateStatus)),
    ("Shortlisted", {CandidateStatus.SHORTLISTED, CandidateStatus.INTERVIEWING, CandidateStatus.HIRED}),
    ("Interviewing", {CandidateStatus.INTERVIEWING, CandidateStatus.HIRED}),
    ("Hired", {CandidateStatus.HIRED}),
]
_BUCKETS = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 101)]


@router.get("")
def analytics(
    job_id: int | None = Query(None, description="Limit to one job; omit for all jobs"),
    top: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    stmt = select(Candidate)
    if job_id is not None:
        get_job_or_404(db, job_id)
        stmt = stmt.where(Candidate.job_id == job_id)
    candidates = db.scalars(stmt).all()
    total = len(candidates)

    status_counts = Counter(c.status for c in candidates)
    level_counts = Counter(c.match_level for c in candidates)
    skill_counts = Counter(s for c in candidates for s in (c.skills or []))
    missing_counts = Counter(s for c in candidates for s in (c.missing_skills or []))
    by_day = Counter(c.created_at.date().isoformat() for c in candidates)
    scores = [c.score for c in candidates]

    return {
        "job_id": job_id,
        "total_jobs": 1 if job_id is not None else db.scalar(select(func.count(Job.id))),
        "total_candidates": total,
        "avg_score": round(sum(scores) / total, 2) if total else None,
        "status_counts": {s.value: status_counts.get(s, 0) for s in CandidateStatus},
        "match_levels": {lvl: level_counts.get(lvl, 0) for lvl in ("Strong", "Moderate", "Weak")},
        "funnel": [
            {"stage": stage, "count": sum(1 for c in candidates if c.status in statuses)}
            for stage, statuses in _FUNNEL
        ],
        "score_distribution": [
            {
                "range": f"{lo}-{min(hi, 100)}",
                "count": sum(1 for s in scores if lo <= s < hi),
            }
            for lo, hi in _BUCKETS
        ],
        "top_skills": [{"skill": s, "count": n} for s, n in skill_counts.most_common(top)],
        "top_missing_skills": [
            {"skill": s, "count": n} for s, n in missing_counts.most_common(top)
        ],
        "uploads_by_day": [{"date": d, "count": by_day[d]} for d in sorted(by_day)],
    }
