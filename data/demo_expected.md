# Demo dataset — expected ranking (rehearsal sheet)

JD: **Senior Backend Engineer (Python)** — must-haves: python, django, aws,
rest, postgres · 4+ years · bachelor's. Nice-to-have: docker, react.

These numbers are **locked** by the LLM cache (`scripts/prewarm_demo.py`), so
they replay identically offline. Re-generate with `scripts/run_demo_offline.py`.

| # | Candidate | Final | sem / skill / exp / edu | One-line reason |
|---|-----------|------:|-------------------------|-----------------|
| 1 | **Aarav Mehta** | **73** | 32 / 100 / 100 / 100 | Clear top: every must-have skill, 8 yrs senior Django+AWS+Postgres, evidence backs each claim. |
| 2 | **Rohan Iyer** | **57** | 29 / 52 / 100 / 100 | Most experienced, but only *related* skills — Flask (≈django), Azure (≈aws), MySQL (≈postgres) → partial credit. |
| 3 | **Neha Kapoor** | **56** | 21 / 100 / 36 / 100 | Perfect must-have coverage, but junior — low years drag her down. |
| 4 | **Sana Khan** | **43** | 12 / 100 / 12 / 60 | **Keyword-stuffed**: lists every skill (skill 100) but vague evidence (sem 12), ~1 yr (exp 12), diploma (edu 60). Not fooled. |
| 5 | **Vikram Singh** | **42** | 24 / 9 / 100 / 100 | Strong & senior, but wrong stack — Java/Spring, no Python/Django/AWS. |
| 6 | **Meera Nair** | **20** | 18 / 0 / 12 / 100 | Frontend engineer (React/JS); no backend must-have overlap. |

## The two stories to tell

**A-vs-B (the headline): Rohan #2 vs Neha #3 — a 1-point gap (57 vs 56).**
The ranker surfaces a genuine hiring trade-off:
- **Rohan** wins on *experience* (more years) but his stack only *resembles*
  the requirements — Flask not Django, Azure not AWS, MySQL not Postgres.
- **Neha** wins on *skill fit* (exact must-haves, 100) but is *junior*.
- Open `/compare?name_a=Rohan Iyer&name_b=Neha Kapoor` to show the feature
  table + verdict deciding it on the final score.

**"Not fooled by keywords": Sana #4.** Her résumé crams 30+ technologies into
a skills line, so skill coverage hits 100 — yet she lands 4th, *below every
genuine mid-tier candidate*. The semantic signal (vague bullets → 12),
thin experience (12), and a diploma vs degree (60) see straight through the
keyword stuffing. This is the slide that wins the "is it real?" question.

## Files
- JD: `data/demo_jd.txt` (mirrored in the frontend's "Load sample" button)
- Résumés: `data/demo/01_aarav_mehta.txt` … `06_meera_nair.txt`
- Upload all six in order for the cleanest live walk-through.
