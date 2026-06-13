"""
Offline, deterministic ranker for the Redrob Intelligent Candidate Discovery
challenge. Pure standard library (json, csv, re, datetime) — no network, no
LLM, no GPU — so the ranking step reproduces inside the sandboxed Docker
container within the 5-minute / 16 GB CPU budget.

Design thesis (grounded in the data + JD):
- The skills[] array is near-uniform random noise — a deliberate keyword-stuffer
  trap. Ranking on skill counts ranks HR Managers and Graphic Designers at the
  top (exactly what the sample_submission baseline does). We do NOT do that.
- The real signal is ROLE FIT (current + past titles) and the free-text summary
  / role descriptions, which genuinely describe applied ML / retrieval / ranking
  work. Behavioral signals modify (multiplier), they don't decide.
"""
