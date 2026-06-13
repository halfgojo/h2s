"""
In-memory job/candidate/result store. Plain dict, no persistence -- matches
the "deterministic, offline, hackathon MVP" guardrail. Swappable for a real
DB later without touching ranking.py or the route handlers' call shapes.
"""
from __future__ import annotations
import uuid

JOBS: dict[str, dict] = {}
# JOBS[job_id] = {"jd": JobSpec, "candidates": [CandidateProfile, ...], "results": [...] | None}


def create_job(jd: dict) -> str:
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"jd": jd, "candidates": [], "results": None}
    return job_id


def get_job(job_id: str) -> dict | None:
    return JOBS.get(job_id)


def add_candidate(job_id: str, profile: dict) -> str:
    candidate_id = str(uuid.uuid4())
    JOBS[job_id]["candidates"].append(profile)
    return candidate_id


def set_results(job_id: str, results: list[dict]) -> None:
    JOBS[job_id]["results"] = results
