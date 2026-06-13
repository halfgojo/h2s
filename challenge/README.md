# Redrob Challenge Ranker

Offline, deterministic top-100 ranker for the Intelligent Candidate Discovery
& Ranking Challenge. Pure standard library — no network, no LLM, no GPU.

## Run
```bash
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
python "[PUB] .../validate_submission.py" submission.csv   # -> Submission is valid.
```
~20s for the full 100,000-candidate pool on CPU (≪ the 5-min / 16 GB budget).

## Why it works (the trap)
The dataset's `skills[]` array is near-uniform random noise — ranking on skill
counts puts HR Managers and Graphic Designers at the top (exactly what the
provided `sample_submission.csv` baseline does). We don't rank on skills.

## Signals (in priority order)
| Component | Weight | What it captures |
|---|---|---|
| **Role fit** | 0.45 | current + past job titles → AI/ML/NLP/IR/search/recsys high; non-engineering honeypots hard-suppressed |
| **Domain fit** | 0.25 | free-text summary + role descriptions vs a retrieval/ranking/NLP/production lexicon (negatives: framework-only, pure-research, CV/speech-only) |
| **Experience** | 0.12 | 5–9y band + months in ML/AI roles; title-chaser penalty |
| **Company** | 0.08 | services-firm (TCS/Infosys/…) penalty; product neutral/boost |
| **Location** | 0.10 | India Tier-1 preferred; outside India down-weighted (no visa) |

Then a **behavioral multiplier** `[0.78–1.10]` from `redrob_signals` (activity
recency, recruiter-response rate, open-to-work, availability/notice,
verification, GitHub) modifies — but never decides — the score. A hard honeypot
gate ensures non-engineering roles can't ride engagement signals into the list.

## Files
- `jd_target.py` — the released JD encoded offline (role tiers, lexicons, prefs)
- `scoring.py` — per-candidate component scores + combination
- `reasoning.py` — grounded, per-candidate reasoning string
- `../rank.py` — CLI entrypoint (jsonl → validator-clean CSV)

## Validation result on the released pool
100/100 genuine AI/ML/NLP/Search/Data-Science roles · 0 honeypots · 0 non-India
· 100/100 unique reasoning strings · scores 0.99 → 0.92, non-increasing.
