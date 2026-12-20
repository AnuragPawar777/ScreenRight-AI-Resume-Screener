"""Matching engine: semantic similarity + explainable composite fit score.

The semantic component uses Sentence Transformers when available and falls back
to TF-IDF cosine similarity, so the service runs without the heavy ML stack.
Raw cosine values are calibrated per backend into a 0-100 scale, because
resume-vs-JD cosine scores never approach 1.0 in practice.
"""

import logging
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Protocol

from app.config import get_settings
from app.services.parser import EDUCATION_RANK, ParsedResume
from app.services.skills import extract_skills, normalize_skill, skill_in_text

logger = logging.getLogger(__name__)

DEFAULT_WEIGHTS = {"skills": 0.40, "semantic": 0.35, "experience": 0.15, "education": 0.10}

# Text longer than this adds little signal and slows embedding.
_MAX_CHARS = 20_000


class SimilarityBackend(Protocol):
    name: str
    # Raw cosine values mapped to 0 and 100 respectively.
    low: float
    high: float

    def similarity(self, a: str, b: str) -> float: ...


class TransformerBackend:
    name = "sentence-transformers"
    low, high = 0.15, 0.75

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def similarity(self, a: str, b: str) -> float:
        from sentence_transformers import util

        emb = self._model.encode([a, b], convert_to_tensor=True)
        return float(util.cos_sim(emb[0], emb[1])[0][0])


class TfidfBackend:
    name = "tfidf"
    low, high = 0.02, 0.45

    def similarity(self, a: str, b: str) -> float:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        try:
            matrix = TfidfVectorizer(
                stop_words="english", ngram_range=(1, 2), sublinear_tf=True
            ).fit_transform([a, b])
        except ValueError:  # empty vocabulary (e.g. only stop words)
            return 0.0
        return float(cosine_similarity(matrix[0], matrix[1])[0][0])


@lru_cache
def get_backend() -> SimilarityBackend:
    settings = get_settings()
    choice = settings.embedding_backend.lower()
    if choice in ("auto", "transformer"):
        try:
            backend = TransformerBackend(settings.embedding_model)
            logger.info("Using sentence-transformers model %s", settings.embedding_model)
            return backend
        except Exception as exc:  # ImportError, or model download failure
            if choice == "transformer":
                raise
            logger.warning("sentence-transformers unavailable (%s); using TF-IDF", exc)
    return TfidfBackend()


def calculate_similarity(resume_text: str, job_desc: str) -> float:
    """Calibrated semantic similarity on a 0-100 scale."""
    if not resume_text.strip() or not job_desc.strip():
        return 0.0
    backend = get_backend()
    raw = backend.similarity(resume_text[:_MAX_CHARS], job_desc[:_MAX_CHARS])
    scaled = (raw - backend.low) / (backend.high - backend.low) * 100
    return max(0.0, min(100.0, scaled))


@dataclass
class JobCriteria:
    description: str
    required_skills: list[str] = field(default_factory=list)
    min_experience_years: float | None = None
    education_level: str | None = None
    weights: dict[str, float] | None = None

    def effective_skills(self) -> list[str]:
        if self.required_skills:
            seen: dict[str, None] = {}
            for s in self.required_skills:
                if s.strip():
                    seen[normalize_skill(s)] = None
            return list(seen)
        return extract_skills(self.description)


@dataclass
class ScoreResult:
    score: float
    match_level: str
    semantic_score: float
    skill_score: float | None
    experience_score: float | None
    education_score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: list[str]


def _match_level(score: float) -> str:
    s = get_settings()
    if score >= s.strong_match_threshold:
        return "Strong"
    if score >= s.moderate_match_threshold:
        return "Moderate"
    return "Weak"


def _normalized_weights(custom: dict[str, float] | None) -> dict[str, float]:
    weights = dict(DEFAULT_WEIGHTS)
    if custom:
        for key, value in custom.items():
            if key in weights and value is not None and value >= 0:
                weights[key] = float(value)
    return weights


def score_resume(resume: ParsedResume, job: JobCriteria) -> ScoreResult:
    explanation: list[str] = []
    components: dict[str, float] = {}

    # Semantic similarity (always available)
    semantic = calculate_similarity(resume.text, job.description)
    components["semantic"] = semantic
    explanation.append(f"Semantic similarity to the job description: {semantic:.0f}/100")

    # Skills
    required = job.effective_skills()
    resume_skills = set(resume.skills)
    matched = [s for s in required if s in resume_skills or skill_in_text(s, resume.text)]
    missing = [s for s in required if s not in matched]
    skill_score: float | None = None
    if required:
        skill_score = len(matched) / len(required) * 100
        components["skills"] = skill_score
        explanation.append(f"Matched {len(matched)} of {len(required)} required skills")
        if missing:
            explanation.append("Missing skills: " + ", ".join(missing))

    # Experience
    experience_score: float | None = None
    if job.min_experience_years:
        if resume.experience_years is None:
            experience_score = 50.0
            explanation.append("Years of experience could not be determined (neutral score)")
        else:
            experience_score = min(1.0, resume.experience_years / job.min_experience_years) * 100
            verdict = "meets" if resume.experience_years >= job.min_experience_years else "below"
            explanation.append(
                f"~{resume.experience_years:g} year{'' if resume.experience_years == 1 else 's'}"
                f" of experience, {verdict} the "
                f"{job.min_experience_years:g}-year requirement"
            )
        components["experience"] = experience_score

    # Education
    education_score: float | None = None
    if job.education_level and job.education_level in EDUCATION_RANK:
        required_rank = EDUCATION_RANK[job.education_level]
        label = job.education_level.replace("_", " ")
        if resume.education_level is None:
            education_score = 50.0
            explanation.append("Education level could not be determined (neutral score)")
        else:
            gap = required_rank - EDUCATION_RANK[resume.education_level]
            education_score = 100.0 if gap <= 0 else 50.0 if gap == 1 else 0.0
            explanation.append(
                f"Education: {resume.education_level.replace('_', ' ')} "
                f"({'meets' if gap <= 0 else 'below'} {label} requirement)"
            )
        components["education"] = education_score

    weights = _normalized_weights(job.weights)
    total_weight = sum(weights[k] for k in components) or 1.0
    score = sum(components[k] * weights[k] for k in components) / total_weight

    return ScoreResult(
        score=round(score, 2),
        match_level=_match_level(score),
        semantic_score=round(semantic, 2),
        skill_score=None if skill_score is None else round(skill_score, 2),
        experience_score=None if experience_score is None else round(experience_score, 2),
        education_score=None if education_score is None else round(education_score, 2),
        matched_skills=matched,
        missing_skills=missing,
        explanation=explanation,
    )
