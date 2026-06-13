# Talent Signal — 3-minute demo script

**One-liner:** an AI recruiter that *ranks* résumés with explainable,
evidence-grounded scores — and isn't fooled by keyword stuffing.

## Before you start (flake-proofing)
```bash
# 1. warm the LLM cache once (locks the demo, makes it offline-safe)
export GROQ_API_KEY=...           # Groq free key
python scripts/prewarm_demo.py

# 2. start backend + frontend
uvicorn backend.api.main:app --port 8000   # terminal 1
cd frontend && npm run dev                 # terminal 2 -> http://localhost:5173
```
Cache is warm, so even if the conference Wi-Fi dies, parsing replays offline.

---

## The walk-through (≈3 min)

**0:00 — The problem (15s).**
"Keyword filters reject good people and pass keyword-stuffers. Recruiters can't
see *why* a résumé matched. We fix both: we rank by signal, and every score is
explained and cited."

**0:15 — Set up (25s).** On the setup screen, click **Load sample** (the Senior
Backend Engineer JD), then upload the six résumés from `data/demo/`. Hit
**Rank candidates**. Call out the live progress states — "it parses the JD,
then each résumé, then ranks."

**0:40 — The shortlist (20s).** Six candidates, scored 0–100.
"**Aarav** is the clear top at 73 — full marks on skills, experience, and
education." Point at the four-signal gauges. "Every score breaks into four
weighted signals; nothing is a black box."

**1:00 — Open the top candidate → evidence (30s).** Expand Aarav.
"Here's the differentiator: the skill chips show exactly what matched and what's
missing, and this **cited evidence line is pulled straight from his résumé** —
not generated, so it can't hallucinate." Read the evidence quote.

**1:30 — Skill gap → learning path (20s).** Scroll to the skill-gap section.
"For a candidate with gaps, we map each missing skill to a curated learning
resource — and fall back to AI suggestions for anything off-catalogue."
(Open a mid-tier candidate if Aarav has no gaps.)

**1:50 — Compare A vs B (40s) — the headline.** Select **Rohan Iyer** and
**Neha Kapoor**, click **Compare**.
"These two are one point apart, and they're a real hiring trade-off. Rohan has
**more years**, but only *adjacent* skills — Flask not Django, Azure not AWS —
so he gets partial credit. Neha has the **exact stack** but is junior. The
feature table shows who wins each signal, and the verdict picks the stronger
overall fit. *This* is the conversation a hiring manager actually wants."

**2:30 — Interview questions (15s).** Back on a candidate, click **Generate**.
"Questions are grounded in that candidate's matched and missing skills — it
probes their strengths and tests their gaps. The only generative step in the
whole product; everything else is deterministic."

**2:45 — Not fooled by keywords + the eval (15s).** Point at **Sana Khan** (#4).
"She lists 30+ technologies — perfect skill score — but lands fourth, below
every genuine candidate, because her evidence is thin and she's junior. We
verify ranking quality with a reproducible eval harness (`scripts/eval.py`):
LLM-labeled relevance, scored with NDCG@5 and MAP against a cosine baseline.
On this set both put the right person first — the harness is the methodology
we'd scale to a real labeled pool."

---

## Honest notes (don't oversell to technical judges)
- The eval currently **ties** the whole-document-cosine baseline: the demo set
  is small (6 candidates, one dominant winner), so there's little ranking
  headroom. The harness is correct and reproducible; it gains teeth on a larger,
  graded candidate pool or with the real sentence-transformers embedder enabled.
- Semantic scores look low (≈12–32) because the offline `SimpleEmbedder`
  (bag-of-words hashing) is active. `pip install sentence-transformers` switches
  `get_embedder()` to all-MiniLM automatically for real semantic matching.

## If something breaks live
- Blank shortlist / network error banner → backend isn't on :8000, or CORS.
- Re-run `scripts/run_demo_offline.py` to prove ranking works without any LLM.
- Expected numbers to rehearse against: `data/demo_expected.md`.
