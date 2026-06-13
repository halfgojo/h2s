# Intelligent Candidate Discovery

An AI recruiter that **ranks** résumés with explainable, evidence-grounded
scores. Deterministic by default — the LLM is used ONLY for parsing
(JD/résumé → JSON), interview-question generation, and learning-path fallback.

## Quick start

### Golden test (no setup beyond numpy)
```bash
pip install numpy
python scripts/test_ranking.py        # asserts Candidate A > B > C
python scripts/test_api.py            # same invariant through the HTTP layer (offline)
```

### Full install + run the API
```bash
pip install -r requirements.txt
export GROQ_API_KEY=gsk_...           # free key from https://console.groq.com
uvicorn backend.api.main:app --reload
```

### LLM parser eyeball tests (need a key)
```bash
export GROQ_API_KEY=gsk_...
python scripts/test_jd_parser.py      # prints the parsed JobSpec
python scripts/test_resume_parser.py  # prints the parsed CandidateProfile
```

## API endpoints
| Method | Path | Purpose |
|---|---|---|
| POST | `/job` | `{jd_text}` → parse JD, returns `job_id` + JobSpec |
| POST | `/resume` | multipart `job_id` + file (.txt/.pdf/.docx) → CandidateProfile |
| POST | `/rank` | `{job_id}` → ranked candidates (sorted by final score) |
| GET | `/results?job_id=` | cached ranking results |
| GET | `/learning-path?job_id=&name=` | missing skills → curated resources (LLM fallback) |
| GET | `/compare?job_id=&name_a=&name_b=` | feature-by-feature table + verdict (deterministic) |
| GET | `/interview-questions?job_id=&name=` | LLM questions grounded in matched/missing skills |

`/learning-path`, `/compare`, `/interview-questions` require `/rank` to have run
first (409 otherwise).

## What's here
```
backend/
  api/
    main.py          FastAPI app — 7 endpoints, thin wrappers over services
    schemas.py        Pydantic models mirroring the frozen dicts
    store.py          in-memory job/candidate/result store
  services/
    skills.py         normalize_skill() + RELATED_SKILLS partial credit
    embeddings.py     real ST model (lazy) + offline SimpleEmbedder fallback
    ranking.py        weighted-semantic + skill + experience + education + explain()
    jd_parser.py      LLM (Groq) -> JobSpec (frozen schema)
    resume_parser.py  text extract -> LLM (Groq) -> CandidateProfile (frozen schema)
    learning.py       skill-gap -> curated learning path + cached LLM fallback
    comparison.py     deterministic A-vs-B feature table + verdict
    interview.py      grounded, cached interview-question generation (LLM)
scripts/            test_ranking + test_api (offline golden) + LLM eyeball tests
data/               golden_dataset.json + demo_jd.txt + sample_resume.txt
                    + skills_learning.json (curated learning catalog)
```

## Design notes
- LLM is isolated to parsing, interview questions, and learning-path fallback;
  ranking, comparison, and both golden tests are fully offline/deterministic.
- All LLM calls that aren't parsing are **cached** so demos don't flake or rate-limit.
- To turn on real semantics: `get_embedder()` already prefers the ST model when installed.
- FAISS is intentionally absent — per-candidate cosine over a handful of chunks
  doesn't need it. Add it only when you index a large candidate pool.

## Next
Phase 5 React dashboard (consumes the endpoints above).
