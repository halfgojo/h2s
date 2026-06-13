# CLAUDE.md — Project Context for Claude Code

> Read this fully before making changes. It encodes decisions already made and
> locked. Do not relitigate the architecture; build on it.

## What this project is
A Proof of Concept for a hackathon: **"Intelligent Candidate Discovery"** — an AI
recruiter that doesn't just filter résumés, it **ranks** them with explainable,
evidence-grounded scores. The selling points are: requirement-aware semantic
matching, a transparent multi-signal score, and explanations that cite the exact
résumé line behind each claim.

## Golden rule of this codebase
**Deterministic by default. The LLM is used ONLY for parsing** (JD → JSON,
résumé → JSON) and for interview-question generation. Everything else — scoring,
ranking, explanations — is plain Python and must stay reproducible and offline.

Concretely:
- Ranking and the golden test never call the LLM and never need a network.
- Explanations are **data-filled templates**, not LLM prose and not score-band
  generic. They name the actual matched/missing skills and quote a real chunk.
- The evidence span is pulled from the retrieval step — it is free, never an LLM call.

## The ranking formula (locked)
```
final = 0.40*semantic + 0.30*skill + 0.20*experience + 0.10*education
```
- **semantic**: importance-WEIGHTED mean of each requirement's best chunk match.
- **skill**: importance-weighted coverage WITH partial credit (0.5) for related
  skills via RELATED_SKILLS (missing aws but has azure → half credit, not zero).
- **experience**: capped ratio min(cand/required, 1.0) — over-qualification doesn't keep scaling.
- **education**: ordinal; meets-or-exceeds = full, one level short = −40.
Weights are intentional; keep them hardcoded for now. Sliders are a late luxury.

## Hard conventions
- Run EVERY extracted skill through `normalize_skill()` (JD side and résumé side).
  Parser casing/alias drift is the #1 silent ranking killer.
- The JobSpec and CandidateProfile JSON schemas are **FROZEN** — see jd_parser.py
  and resume_parser.py. Downstream code depends on them. Don't change shapes casually.
- **No FAISS yet.** Per-candidate scoring is cosine over that candidate's own
  handful of chunks (tiny numpy). FAISS only earns its place at large pool scale.
- After ANY change, `python scripts/test_ranking.py` must still print
  `Candidate A > Candidate B > Candidate C`. That assertion is the regression gate.

## Project layout
```
backend/services/  skills.py · embeddings.py · ranking.py · jd_parser.py · resume_parser.py
scripts/           test_ranking.py (offline golden) · test_jd_parser.py · test_resume_parser.py
data/              golden_dataset.json · demo_jd.txt · sample_resume.txt
```
- `embeddings.get_embedder()` returns the real all-MiniLM-L6-v2 if
  sentence-transformers is installed, else an offline SimpleEmbedder. Ranking code
  must not care which.

## Build order (do NOT skip ahead)
1. ✅ DONE: deterministic ranking core + golden test (this slice).
2. Verify LLM parsers with a key (eyeball test_jd_parser / test_resume_parser),
   then freeze the schemas.
3. Phase 4 — FastAPI: wrap `rank()` and the parsers in endpoints. Endpoint output
   must equal the script output (regression check).
4. Phase 5 — React dashboard: Upload JD → Upload résumés → ranked Shortlist.
5. Phase 6 — the differentiators, in priority order:
   - Candidate Detail (sub-scores + ✓/✗ skills + evidence span + explanation)
   - Skill-Gap + Learning Path (curated skills_learning.json + LLM fallback)
   - Candidate A-vs-B comparison (feature table + verdict) — HIGH demo impact, protect time
   - Interview Question Generator (LLM, grounded in matched/missing skills) — bonus

## Demo flow we are building toward
Upload JD → Upload 5 résumés → AI ranking → open Candidate #1 → show evidence →
show missing skills → show learning path → compare A vs B → generate interview questions.

## Guardrails for you, Claude Code
- Build the smallest working vertical slice first; keep the golden test green.
- Cache anything that hits the LLM so demos don't flake or rate-limit.
- Prefer extending existing services over adding new abstractions.
- If you think the architecture should change, say so explicitly and wait — don't
  silently refactor the locked decisions above.

## Frontend (Phase 5)
- `frontend/src/api.js` is the **single source of truth** for the API contract.
  Every endpoint path, query param, and response shape the UI assumes is
  documented at the top of that file. ALL `fetch` calls go through it — no
  component talks to the network directly. If a route or shape changes, edit
  `api.js` only.
- Dev ports are locked: **5173** (Vite frontend) and **8000** (FastAPI backend).
  The frontend reads `VITE_API_BASE` (defaults to `http://localhost:8000`).
- The backend MUST allow CORS from `http://localhost:5173` (see CORSMiddleware
  in `backend/api/main.py`) or the browser blocks every call.
```
