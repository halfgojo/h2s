"""
Pre-warm the LLM cache for the demo dataset.

Parses the demo JD and every résumé in data/demo/ ONCE (hitting the LLM),
storing the results in data/.llm_cache/. After this runs, the entire demo
replays offline -- parse_jd / parse_resume hit the cache and never call the
LLM again, even if GROQ_API_KEY is unset or the network is down.

    export GROQ_API_KEY=...
    python scripts/prewarm_demo.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services import cache                      # noqa: E402
from backend.services.jd_parser import parse_jd         # noqa: E402
from backend.services.resume_parser import parse_resume  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
JD = ROOT / "data" / "demo_jd.txt"
RESUMES = sorted((ROOT / "data" / "demo").glob("*.txt"))


def main():
    print(f"Pre-warming cache for 1 JD + {len(RESUMES)} résumés…\n")

    spec = parse_jd(JD.read_text())
    print(f"  JD     ✓ {spec['title']}")

    for r in RESUMES:
        prof = parse_resume(str(r))
        print(f"  résumé ✓ {r.name:<22} -> {prof['name']}")

    print(f"\nCache now holds: {cache.stats()}")
    print("Demo will replay offline. Try: TALENT_NO_CACHE unset, GROQ unset.")


if __name__ == "__main__":
    main()
