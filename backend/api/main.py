"""
FastAPI layer -- thin wrappers over backend.services.*. No new logic: parsing,
embedding, and ranking are unchanged and remain deterministic/offline once a
JobSpec and CandidateProfile dicts exist.

    uvicorn backend.api.main:app --reload
"""
from __future__ import annotations
import json
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from . import store
from .schemas import (
    CompareResponse, InterviewQuestionsResponse, JobCreateRequest,
    JobCreateResponse, LearningPathResponse, RankRequest, RankResponse,
    ResumeUploadResponse,
)
from ..services.comparison import compare
from ..services.embeddings import get_embedder
from ..services.interview import generate_questions
from ..services.jd_parser import parse_jd
from ..services.learning import learning_path
from ..services.ranking import explain, rank
from ..services.resume_parser import parse_resume

app = FastAPI(title="Intelligent Candidate Discovery")

# Dev: the Vite frontend runs on :5173. Browser blocks cross-origin calls to
# :8000 unless we allow it here.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_RESUME_EXTS = {".txt", ".pdf", ".docx"}
MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5MB


@app.post("/job", response_model=JobCreateResponse)
def create_job(req: JobCreateRequest):
    try:
        jd = parse_jd(req.jd_text)
    except (json.JSONDecodeError, KeyError) as e:
        raise HTTPException(status_code=502, detail=f"JD parsing failed: {e}")

    job_id = store.create_job(jd)
    return {"job_id": job_id, "jd": jd}


@app.post("/resume", response_model=ResumeUploadResponse)
async def upload_resume(job_id: str = Form(...), file: UploadFile = File(...)):
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown job_id: {job_id}")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_RESUME_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type {ext!r}; allowed: {sorted(ALLOWED_RESUME_EXTS)}",
        )

    content = await file.read()
    if len(content) > MAX_RESUME_BYTES:
        raise HTTPException(status_code=413, detail="Resume file too large")

    with tempfile.NamedTemporaryFile(suffix=ext, delete=True) as tmp:
        tmp.write(content)
        tmp.flush()
        try:
            profile = parse_resume(tmp.name)
        except (json.JSONDecodeError, KeyError) as e:
            raise HTTPException(status_code=502, detail=f"Resume parsing failed: {e}")

    candidate_id = store.add_candidate(job_id, profile)
    return {"candidate_id": candidate_id, "profile": profile}


@app.post("/rank", response_model=RankResponse)
def run_rank(req: RankRequest):
    job = store.get_job(req.job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown job_id: {req.job_id}")
    if not job["candidates"]:
        raise HTTPException(status_code=400, detail="No candidates uploaded for this job yet")

    embedder = get_embedder()
    scored = rank(job["jd"], job["candidates"], embedder)
    for s in scored:
        s["explanation"] = explain(s)

    store.set_results(req.job_id, scored)
    return {"job_id": req.job_id, "results": scored}


@app.get("/results", response_model=RankResponse)
def get_results(job_id: str):
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown job_id: {job_id}")
    if job["results"] is None:
        raise HTTPException(status_code=409, detail="Job has not been ranked yet -- call /rank first")

    return {"job_id": job_id, "results": job["results"]}


# --- Phase 6 differentiators ---

def _ranked_job(job_id: str) -> dict:
    """Fetch a job that has been ranked, or raise 404/409."""
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown job_id: {job_id}")
    if job["results"] is None:
        raise HTTPException(status_code=409, detail="Job has not been ranked yet -- call /rank first")
    return job


def _find_result(job: dict, name: str) -> dict:
    for r in job["results"]:
        if r["name"] == name:
            return r
    raise HTTPException(status_code=404, detail=f"No ranked candidate named {name!r}")


@app.get("/learning-path", response_model=LearningPathResponse)
def get_learning_path(job_id: str, name: str):
    job = _ranked_job(job_id)
    result = _find_result(job, name)
    try:
        path = learning_path(result["missing"])
    except KeyError as e:  # missing GROQ_API_KEY during LLM fallback
        raise HTTPException(status_code=502, detail=f"Learning-path LLM fallback failed: {e}")
    return {"job_id": job_id, "name": name, "missing": result["missing"], "learning_path": path}


@app.get("/compare", response_model=CompareResponse)
def compare_candidates(job_id: str, name_a: str, name_b: str):
    job = _ranked_job(job_id)
    a = _find_result(job, name_a)
    b = _find_result(job, name_b)
    result = compare(a, b)
    return {"job_id": job_id, **result}


@app.get("/interview-questions", response_model=InterviewQuestionsResponse)
def interview_questions(job_id: str, name: str):
    job = _ranked_job(job_id)
    result = _find_result(job, name)
    try:
        questions = generate_questions(job["jd"], result)
    except KeyError as e:  # missing GROQ_API_KEY
        raise HTTPException(status_code=502, detail=f"Interview-question generation failed: {e}")
    return {"job_id": job_id, "name": name, "questions": questions}
