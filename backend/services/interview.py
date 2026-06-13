"""
Interview Question Generator. The ONE place beyond parsing where the LLM is
allowed (per the golden rule). Questions are GROUNDED in the candidate's
matched/missing skills and the JD, not generic. Results are CACHED so the demo
never flakes or rate-limits.
"""
from __future__ import annotations
import json

# Cache key -> questions. Deterministic inputs (jd title + matched + missing)
# mean the same candidate/JD never re-hits the LLM.
_cache: dict[tuple, list[str]] = {}


def _cache_key(jd: dict, result: dict) -> tuple:
    return (jd.get("title", ""), tuple(result["matched"]), tuple(result["missing"]))


def generate_questions(jd: dict, result: dict, n: int = 5) -> list[str]:
    """Generate `n` interview questions grounded in this candidate's profile."""
    key = _cache_key(jd, result)
    if key in _cache:
        return _cache[key]

    matched = ", ".join(result["matched"]) or "none"
    missing = ", ".join(result["missing"]) or "none"
    prompt = (
        f"You are a technical interviewer. The role is '{jd.get('title', 'the role')}'.\n"
        f"The candidate ALREADY HAS these skills: {matched}.\n"
        f"The candidate is MISSING these required skills: {missing}.\n\n"
        f"Write exactly {n} interview questions: probe depth on the skills they "
        f"have, and gently test the missing ones to gauge ramp-up ability. "
        f"Return ONLY valid JSON, no markdown: a list of {n} question strings."
    )

    import os
    from groq import Groq  # lazy import
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    msg = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()
    try:
        questions = json.loads(raw)
        if not isinstance(questions, list):
            questions = []
    except json.JSONDecodeError:
        questions = []

    _cache[key] = questions
    return questions
