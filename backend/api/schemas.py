"""
Pydantic request/response models for the FastAPI layer.

These mirror the FROZEN JobSpec / CandidateProfile / score dicts from
backend.services.{jd_parser,resume_parser,ranking} 1:1 -- no shape changes.
"""
from __future__ import annotations
from pydantic import BaseModel, Field


class Requirement(BaseModel):
    text: str
    importance: float


class JobSpec(BaseModel):
    title: str
    required_skills: list[str]
    nice_to_have_skills: list[str]
    skill_importance: dict[str, float]
    min_experience_years: float
    required_education: str
    requirements: list[Requirement]


class CandidateProfile(BaseModel):
    name: str
    skills: list[str]
    total_experience_years: float
    highest_education: str
    chunks: list[str]


class CandidateResult(BaseModel):
    name: str
    final: int
    semantic: int
    skill: int
    experience: int
    education: int
    matched: list[str]
    missing: list[str]
    evidence: str
    explanation: str


class JobCreateRequest(BaseModel):
    jd_text: str = Field(min_length=1)


class JobCreateResponse(BaseModel):
    job_id: str
    jd: JobSpec


class ResumeUploadResponse(BaseModel):
    candidate_id: str
    profile: CandidateProfile


class RankRequest(BaseModel):
    job_id: str


class RankResponse(BaseModel):
    job_id: str
    results: list[CandidateResult]


# --- Phase 6 differentiators ---

class LearningResource(BaseModel):
    title: str
    url: str


class SkillLearning(BaseModel):
    skill: str
    source: str  # "curated" | "llm" | "none"
    resources: list[LearningResource]


class LearningPathResponse(BaseModel):
    job_id: str
    name: str
    missing: list[str]
    learning_path: list[SkillLearning]


class FeatureRow(BaseModel):
    feature: str
    a: str
    b: str
    winner: str


class CompareResponse(BaseModel):
    job_id: str
    a: CandidateResult
    b: CandidateResult
    table: list[FeatureRow]
    verdict: str


class InterviewQuestionsResponse(BaseModel):
    job_id: str
    name: str
    questions: list[str]
