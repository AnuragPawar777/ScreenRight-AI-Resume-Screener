"""Glue between persisted models and the matching engine."""

from sqlalchemy.orm import Session

from app.models.candidate import Candidate, Job
from app.services.ai_engine import JobCriteria, ScoreResult, score_resume
from app.services.parser import ParsedResume


def criteria_for(job: Job) -> JobCriteria:
    return JobCriteria(
        description=f"{job.title}\n{job.description}",
        required_skills=list(job.required_skills or []),
        min_experience_years=job.min_experience_years,
        education_level=job.education_level,
        weights=job.weights,
    )


def apply_score(candidate: Candidate, result: ScoreResult) -> None:
    candidate.score = result.score
    candidate.match_level = result.match_level
    candidate.semantic_score = result.semantic_score
    candidate.skill_score = result.skill_score
    candidate.experience_score = result.experience_score
    candidate.education_score = result.education_score
    candidate.matched_skills = result.matched_skills
    candidate.missing_skills = result.missing_skills
    candidate.explanation = result.explanation


def parsed_from_candidate(candidate: Candidate) -> ParsedResume:
    return ParsedResume(
        text=candidate.resume_text,
        name=candidate.name,
        email=candidate.email,
        phone=candidate.phone,
        skills=list(candidate.skills or []),
        experience_years=candidate.experience_years,
        education_level=candidate.education_level,
    )


def rescore_job(db: Session, job: Job) -> int:
    """Recompute every candidate's score after the job's criteria change."""
    criteria = criteria_for(job)
    for candidate in job.candidates:
        apply_score(candidate, score_resume(parsed_from_candidate(candidate), criteria))
    db.commit()
    return len(job.candidates)
