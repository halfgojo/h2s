"""
Skill-Gap -> Learning Path.

Deterministic by default: missing skills are looked up in a CURATED catalog
(data/skills_learning.json). Only when a skill is absent from the catalog do we
fall back to the LLM -- and that fallback is CACHED so demos never flake or
rate-limit (per the project guardrails). Curated lookups need no network.
"""
from __future__ import annotations
import json
from pathlib import Path
from .skills import normalize_skill

_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "skills_learning.json"
_catalog_cache: dict | None = None
_llm_cache: dict[str, list[dict]] = {}  # skill -> resources, cached LLM fallback


def _catalog() -> dict:
    global _catalog_cache
    if _catalog_cache is None:
        _catalog_cache = json.loads(_CATALOG_PATH.read_text())
    return _catalog_cache


def _llm_resources(skill: str) -> list[dict]:
    """LLM fallback for a skill not in the curated catalog. Cached."""
    if skill in _llm_cache:
        return _llm_cache[skill]
    import os
    from groq import Groq  # lazy import
    prompt = (
        f"Suggest exactly 2 high-quality, free online learning resources for the "
        f"technical skill '{skill}'. Return ONLY valid JSON, no markdown: "
        f'[{{"title": str, "url": str}}]'
    )
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    msg = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()
    try:
        resources = json.loads(raw)
    except json.JSONDecodeError:
        resources = []
    _llm_cache[skill] = resources
    return resources


def learning_path(missing_skills, use_llm_fallback: bool = True) -> list[dict]:
    """For each missing skill, return curated resources, or LLM fallback.

    Returns: [{"skill": str, "source": "curated"|"llm"|"none", "resources": [...]}]
    """
    catalog = _catalog()
    out = []
    for raw in missing_skills:
        sk = normalize_skill(raw)
        if sk in catalog:
            out.append({"skill": sk, "source": "curated", "resources": catalog[sk]})
        elif use_llm_fallback:
            out.append({"skill": sk, "source": "llm", "resources": _llm_resources(sk)})
        else:
            out.append({"skill": sk, "source": "none", "resources": []})
    return out
