"""
GOLDEN RANKING TEST -- run this after every change.

Fully offline and deterministic: it consumes the FROZEN golden_dataset.json
(pre-parsed JD + candidates), so it never touches the LLM and never flakes.
If A > B > C stops holding, you broke the ranking logic. Fail loud.

    python scripts/test_ranking.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.ranking import rank, explain          # noqa: E402
from backend.services.embeddings import get_embedder         # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "golden_dataset.json"


def main():
    blob = json.loads(DATA.read_text())
    jd, cands, expected = blob["jd"], blob["candidates"], blob["expected_order"]

    embedder = get_embedder()
    backend = type(embedder).__name__
    results = rank(jd, cands, embedder)

    print(f"\nRanking for: {jd['title']}   (embedder: {backend})\n" + "-" * 64)
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['name']:<12} {r['final']:>3}   "
              f"[sem {r['semantic']:>3} | skill {r['skill']:>3} | "
              f"exp {r['experience']:>3} | edu {r['education']:>3}]")
        print(f"   {explain(r)}\n")

    order = [r["name"] for r in results]
    assert order == expected, f"GOLDEN FAILED: got {order}, expected {expected}"
    print("-" * 64)
    print(f"GOLDEN PASSED: order is {' > '.join(order)}")


if __name__ == "__main__":
    main()
