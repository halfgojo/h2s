"""
JD Parser. The ONLY job here that needs an LLM is turning prose into structure.
Everything after this (embeddings, ranking) is deterministic.

Returns a JobSpec dict whose schema is FROZEN -- ranking.py depends on it:
  title, required_skills[], nice_to_have_skills[], skill_importance{},
  min_experience_years, required_education, requirements[{text, importance}]
"""
from __future__ import annotations
import json
from . import cache
from .skills import normalize_skill

JD_PROMPT = """You are a job-description analyst. Extract structured requirements.
Return ONLY valid JSON, no markdown, no commentary.

Rules:
- Normalize skills to lowercase canonical form ("ReactJS" -> "react").
- Mark must-have vs nice based on language ("required/must/strong" = must,
  "bonus/plus/preferred" = nice).
- Give each required skill an importance 0.1-1.0 (core skills 1.0, minor 0.3-0.5).
- min_experience_years is a number (lower bound of any range; 0 if absent).
- required_education: none|diploma|bachelor|master|phd.
- requirements[] is one entry per distinct need, each with a short `text` and
  `importance` 0.1-1.0. Do NOT invent requirements not in the text.

Schema:
{
  "title": str,
  "required_skills": [str],
  "nice_to_have_skills": [str],
  "skill_importance": {str: number},
  "min_experience_years": number,
  "required_education": str,
  "requirements": [{"text": str, "importance": number}]
}

JOB DESCRIPTION:
"""


def _llm(prompt: str) -> str:
    """Swap this for your provider. Groq (OpenAI-compatible) shown; reads key from env."""
    import os
    from groq import Groq  # lazy import
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    msg = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.choices[0].message.content


def _normalize(spec: dict) -> dict:
    spec["required_skills"] = [normalize_skill(s) for s in spec.get("required_skills", [])]
    spec["nice_to_have_skills"] = [normalize_skill(s) for s in spec.get("nice_to_have_skills", [])]
    spec["skill_importance"] = {normalize_skill(k): v
                                for k, v in spec.get("skill_importance", {}).items()}
    return spec


def parse_jd(jd_text: str) -> dict:
    cached = cache.get("jd", jd_text)
    if cached is not None:
        return cached
    raw = _llm(JD_PROMPT + jd_text).strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()
    spec = _normalize(json.loads(raw))
    cache.put("jd", jd_text, spec)
    return spec
