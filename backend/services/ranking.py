"""
Ranking engine -- the heart of the system. Fully deterministic.

FinalScore = 0.40*semantic + 0.30*skill + 0.20*experience + 0.10*education

Improvements baked in (your refinements):
- skill:     importance-weighted coverage with PARTIAL CREDIT for related skills
             (missing aws but has azure -> half credit, not zero).
- semantic:  importance-WEIGHTED mean of per-requirement best match, so missing
             a core requirement (python) hurts more than a minor one (docker).
- experience: capped ratio -- being over-qualified does not keep scaling.
- explanation: DATA-FILLED, not score-band generic, and the evidence span is
             pulled straight from the retrieval step (free, no LLM).
"""
from __future__ import annotations
from .skills import normalize_skill, related_to, PARTIAL_CREDIT
from .embeddings import cosine

WEIGHTS = {"semantic": 0.40, "skill": 0.30, "experience": 0.20, "education": 0.10}
EDU_LEVEL = {"none": 0, "diploma": 1, "bachelor": 2, "master": 3, "phd": 4}


def _skill_score(jd, cand_skills):
    cand = {normalize_skill(s) for s in cand_skills}
    importance = jd.get("skill_importance", {})
    earned, total_w, matched, missing = 0.0, 0.0, [], []
    for raw in jd["required_skills"]:
        sk = normalize_skill(raw)
        w = importance.get(sk, 1.0)
        total_w += w
        if sk in cand:
            earned += w
            matched.append(sk)
        elif related_to(sk, cand):
            earned += w * PARTIAL_CREDIT  # related-skill partial credit
            missing.append(sk)
        else:
            missing.append(sk)
    score = 100 * earned / total_w if total_w else 0
    return score, matched, missing


def _semantic_score(jd, chunk_embs, embedder):
    """Importance-weighted mean of each requirement's best chunk match."""
    reqs = jd["requirements"]
    req_embs = embedder.encode([r["text"] for r in reqs])
    if chunk_embs is None or len(chunk_embs) == 0:
        return 0.0, None
    num, den, best_sim, best_idx = 0.0, 0.0, -1.0, 0
    for r, re_emb in zip(reqs, req_embs):
        sims = [cosine(re_emb, ce) for ce in chunk_embs]
        top = max(sims)
        if top > best_sim:
            best_sim, best_idx = top, sims.index(top)
        w = r.get("importance", 1.0)
        num += max(top, 0.0) * w
        den += w
    return (100 * num / den if den else 0.0), best_idx


def _experience_score(jd, cand):
    req = max(jd.get("min_experience_years", 0), 1)
    return 100 * min(cand.get("total_experience_years", 0) / req, 1.0)


def _education_score(jd, cand):
    gap = EDU_LEVEL.get(cand.get("highest_education", "none"), 0) \
        - EDU_LEVEL.get(jd.get("required_education", "none"), 0)
    return 100 if gap >= 0 else max(0, 100 + gap * 40)  # one level short = -40


def score_candidate(jd, cand, embedder):
    chunks = cand.get("chunks", [])
    chunk_embs = embedder.encode(chunks) if chunks else None

    semantic, ev_idx = _semantic_score(jd, chunk_embs, embedder)
    skill, matched, missing = _skill_score(jd, cand.get("skills", []))
    experience = _experience_score(jd, cand)
    education = _education_score(jd, cand)

    final = (WEIGHTS["semantic"] * semantic + WEIGHTS["skill"] * skill
             + WEIGHTS["experience"] * experience + WEIGHTS["education"] * education)

    evidence = chunks[ev_idx] if (chunks and ev_idx is not None) else ""
    return {
        "name": cand["name"],
        "semantic": round(semantic), "skill": round(skill),
        "experience": round(experience), "education": round(education),
        "final": round(final),
        "matched": matched, "missing": missing, "evidence": evidence,
    }


def rank(jd, candidates, embedder):
    scored = [score_candidate(jd, c, embedder) for c in candidates]
    scored.sort(key=lambda s: s["final"], reverse=True)
    return scored


def explain(s) -> str:
    """Data-filled explanation. Specific by construction, deterministic."""
    parts = []
    if s["matched"]:
        parts.append("Strong on " + ", ".join(s["matched"]) + ".")
    if s["missing"]:
        parts.append("Missing " + ", ".join(s["missing"]) + ".")
    parts.append(f"{s['experience']}% experience alignment.")
    if s["evidence"]:
        parts.append(f'Evidence: "{s["evidence"]}"')
    return " ".join(parts)
