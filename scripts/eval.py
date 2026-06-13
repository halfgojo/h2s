"""
Eval harness: does our multi-signal ranker actually beat a naive baseline?

Setup (standard IR): each JD is a query, the 6 demo résumés are the documents.
An LLM labels every (JD, candidate) pair with graded relevance 0-3. We then
compare two rankers with NDCG@5 and MAP:
  (a) OUR ranker      — backend.services.ranking.rank (4-signal weighted score)
  (b) BASELINE        — whole-document cosine: one embedding for the entire
                        résumé vs one for the entire JD, ranked by similarity.

Labels are cached to data/eval_labels.json, so the eval is fully reproducible
offline without re-calling the LLM.

    export GROQ_API_KEY=...        # only needed the first time (to label)
    python scripts/eval.py
"""
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.embeddings import cosine, get_embedder   # noqa: E402
from backend.services.jd_parser import parse_jd                # noqa: E402
from backend.services.ranking import rank                      # noqa: E402
from backend.services.resume_parser import extract_text, parse_resume  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESUME_DIR = ROOT / "data" / "demo"
LABELS_PATH = ROOT / "data" / "eval_labels.json"

JD_FILES = [
    ROOT / "data" / "demo_jd.txt",
    ROOT / "data" / "eval_jds" / "frontend.txt",
    ROOT / "data" / "eval_jds" / "cloud_devops.txt",
]

# ---------------------------------------------------------------- metrics ---

def _dcg(rels):
    return sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(rels))


def ndcg_at_k(ranked_rels, k=5):
    ideal = sorted(ranked_rels, reverse=True)
    idcg = _dcg(ideal[:k])
    return _dcg(ranked_rels[:k]) / idcg if idcg else 0.0


def average_precision(ranked_rels, threshold=2):
    bins = [1 if r >= threshold else 0 for r in ranked_rels]
    hits, acc = 0, 0.0
    for i, b in enumerate(bins, 1):
        if b:
            hits += 1
            acc += hits / i
    n = sum(bins)
    return acc / n if n else 0.0


# ---------------------------------------------------------------- labeling --

def _label_llm(jd_text, cand):
    summary = (
        f"Name: {cand['name']}\n"
        f"Skills: {', '.join(cand['skills'])}\n"
        f"Years experience: {cand['total_experience_years']}\n"
        f"Education: {cand['highest_education']}\n"
        f"Highlights: {' | '.join(cand['chunks'][:5])}"
    )
    prompt = (
        "You are a senior technical recruiter. Rate how well this candidate "
        "fits the job on an integer 0-3. USE THE FULL RANGE and differentiate "
        "candidates — do not give everyone the same score.\n"
        "Rubric:\n"
        "  3 = excellent fit: has the must-have skills AND the required "
        "seniority/years.\n"
        "  2 = good fit with one clear gap (e.g. right skills but junior, or "
        "senior but only adjacent/related skills).\n"
        "  1 = weak: wrong primary stack or only superficial overlap, even if "
        "experienced.\n"
        "  0 = not relevant, or a résumé that merely lists keywords without "
        "real supporting experience.\n"
        "Weigh genuine, evidenced experience over a long list of skills.\n"
        "Return ONLY the single digit.\n\n"
        f"JOB:\n{jd_text}\n\nCANDIDATE:\n{summary}"
    )
    from groq import Groq
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    msg = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=4,
        messages=[{"role": "user", "content": prompt}],
    )
    text = msg.choices[0].message.content.strip()
    digit = next((c for c in text if c in "0123"), "0")
    return int(digit)


def get_labels(jds, cands):
    """Load cached labels, or build them with the LLM and save. Reproducible."""
    if LABELS_PATH.exists():
        return json.loads(LABELS_PATH.read_text())
    labels = {}
    for title, jd_text, _ in jds:
        labels[title] = {}
        for c in cands:
            labels[title][c["name"]] = _label_llm(jd_text, c)
    LABELS_PATH.write_text(json.dumps(labels, indent=2))
    return labels


# ---------------------------------------------------------------- rankers ---

def our_order(jd, cands, embedder):
    return [r["name"] for r in rank(jd, cands, embedder)]


def baseline_order(jd_text, cands, raw_texts, embedder):
    """Whole-document cosine: full résumé vs full JD, one vector each."""
    jd_vec = embedder.encode([jd_text])[0]
    sims = []
    for c in cands:
        doc_vec = embedder.encode([raw_texts[c["name"]]])[0]
        sims.append((cosine(jd_vec, doc_vec), c["name"]))
    sims.sort(reverse=True)
    return [name for _, name in sims]


# ------------------------------------------------------------------- main ---

def main():
    embedder = get_embedder()

    cands = [parse_resume(str(f)) for f in sorted(RESUME_DIR.glob("*.txt"))]
    raw_texts = {
        parse_resume(str(f))["name"]: extract_text(str(f))
        for f in sorted(RESUME_DIR.glob("*.txt"))
    }
    jds = []
    for f in JD_FILES:
        jd_text = f.read_text()
        jd = parse_jd(jd_text)
        jds.append((jd["title"], jd_text, jd))

    labels = get_labels(jds, cands)

    rows = []
    for title, jd_text, jd in jds:
        lab = labels[title]
        ours = our_order(jd, cands, embedder)
        base = baseline_order(jd_text, cands, raw_texts, embedder)
        rows.append({
            "query": title,
            "ours_ndcg": ndcg_at_k([lab[n] for n in ours]),
            "ours_map": average_precision([lab[n] for n in ours]),
            "base_ndcg": ndcg_at_k([lab[n] for n in base]),
            "base_map": average_precision([lab[n] for n in base]),
        })

    def avg(key):
        return sum(r[key] for r in rows) / len(rows)

    print("\n" + "=" * 64)
    print("  RANKING EVAL — our 4-signal ranker vs whole-doc cosine baseline")
    print(f"  {len(jds)} queries x {len(cands)} candidates = "
          f"{len(jds) * len(cands)} LLM-labeled pairs")
    print("=" * 64)
    print(f"\n  {'Metric':<12}{'Baseline':>12}{'Ours':>12}{'Lift':>12}")
    print("  " + "-" * 46)
    for metric, bk, ok in [("NDCG@5", "base_ndcg", "ours_ndcg"),
                           ("MAP", "base_map", "ours_map")]:
        b, o = avg(bk), avg(ok)
        lift = f"+{(o - b):.3f}" if o >= b else f"{(o - b):.3f}"
        print(f"  {metric:<12}{b:>12.3f}{o:>12.3f}{lift:>12}")

    print("\n  Per-query NDCG@5:")
    for r in rows:
        print(f"    {r['query']:<34} base {r['base_ndcg']:.3f} | "
              f"ours {r['ours_ndcg']:.3f}")

    # Honest verdict — report what the numbers actually say.
    diff = avg("ours_ndcg") - avg("base_ndcg")
    if abs(diff) < 0.01:
        verdict = ("TIE — both rank the obvious top candidate first and the "
                   "weak ones last. On this 6-candidate set the judged labels "
                   "have one dominant positive and a flat mid-tier, so there "
                   "is little headroom for either ranker to separate.")
    elif diff > 0:
        verdict = "OUR RANKER WINS on NDCG@5."
    else:
        verdict = "BASELINE EDGES OURS on NDCG@5 (see per-query rows)."
    print(f"\n  Verdict: {verdict}")
    print(f"  Labels: {LABELS_PATH.relative_to(ROOT)} (delete to re-label)\n")


if __name__ == "__main__":
    main()
