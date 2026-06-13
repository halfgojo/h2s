"""
Run the full demo ranking OFFLINE, straight from the warmed cache.

Intended to be run with GROQ_API_KEY unset (or the network down): if anything
were a cache miss it would crash trying to call the LLM. Reaching the ranking
table therefore proves the demo replays without the LLM.

    python scripts/prewarm_demo.py        # once, with a key
    unset GROQ_API_KEY
    python scripts/run_demo_offline.py     # must still print the full ranking
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.embeddings import get_embedder       # noqa: E402
from backend.services.jd_parser import parse_jd            # noqa: E402
from backend.services.ranking import explain, rank         # noqa: E402
from backend.services.resume_parser import parse_resume    # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
JD = ROOT / "data" / "demo_jd.txt"
RESUMES = sorted((ROOT / "data" / "demo").glob("*.txt"))


def main():
    jd = parse_jd(JD.read_text())
    cands = [parse_resume(str(r)) for r in RESUMES]
    results = rank(jd, cands, get_embedder())

    print(f"\nRanking: {jd['title']}  (offline replay)\n" + "-" * 70)
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['name']:<14} {r['final']:>3}  "
              f"[sem {r['semantic']:>3} | skill {r['skill']:>3} | "
              f"exp {r['experience']:>3} | edu {r['education']:>3}]")
        print(f"   {explain(r)}\n")
    print("-" * 70)
    print("OFFLINE REPLAY OK: " + " > ".join(r["name"] for r in results))


if __name__ == "__main__":
    main()
