from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.candidate import CandidateStatus
from app.services.parser import EDUCATION_LEVELS

EducationLevel = Literal["high_school", "diploma", "bachelor", "master", "phd"]
assert set(EDUCATION_LEVELS) == set(EducationLevel.__args__)  # keep in sync


class Weights(BaseModel):
    skills: float | None = Field(None, ge=0)
    semantic: float | None = Field(None, ge=0)
    experience: float | None = Field(None, ge=0)
    education: float | None = Field(None, ge=0)


class JobBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    required_skills: list[str] = Field(default_factory=list)
    min_experience_years: float | None = Field(None, ge=0, le=50)
    education_level: EducationLevel | None = None
    location: str | None = Field(None, max_length=200)
    weights: Weights | None = None

    @field_validator("required_skills")
    @classmethod
    def _clean_skills(cls, v: list[str]) -> list[str]:
        return [s.strip() for s in v if s and s.strip()]


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, min_length=1)
    required_skills: list[str] | None = None
    min_experience_years: float | None = Field(None, ge=0, le=50)
    education_level: EducationLevel | None = None
    location: str | None = Field(None, max_length=200)
    weights: Weights | None = None


class JobOut(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    effective_skills: list[str] = Field(default_factory=list)
    candidate_count: int = 0
    shortlisted_count: int = 0
    avg_score: float | None = None


class CandidateSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    name: str | None
    email: str | None
    phone: str | None
    filename: str
    skills: list[str]
    experience_years: float | None
    education_level: str | None
    score: float
    semantic_score: float | None
    skill_score: float | None
    experience_score: float | None
    education_score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: list[str]
    match_level: str
    status: CandidateStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


class CandidateDetail(CandidateSummary):
    resume_text: str


class CandidateUpdate(BaseModel):
    status: CandidateStatus | None = None
    notes: str | None = Field(None, max_length=10_000)
    name: str | None = Field(None, max_length=200)
    email: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=50)


class BulkStatusUpdate(BaseModel):
    ids: list[int] = Field(..., min_length=1, max_length=1000)
    status: CandidateStatus


class BulkDelete(BaseModel):
    ids: list[int] = Field(..., min_length=1, max_length=1000)


class UploadError(BaseModel):
    filename: str
    error: str


class UploadResult(BaseModel):
    created: list[CandidateSummary]
    errors: list[UploadError]


class QuickScoreResult(BaseModel):
    name: str | None
    email: str | None
    phone: str | None
    skills: list[str]
    experience_years: float | None
    education_level: str | None
    score: float
    match_level: str
    semantic_score: float
    skill_score: float | None
    experience_score: float | None
    education_score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: list[str]
