#!/usr/bin/env python3
"""
Redrob challenge ranker — produces the top-100 submission CSV.

    python rank.py --candidates ./candidates.jsonl --out ./submission.csv

Pure standard library. No network, no LLM, no GPU. Runs end-to-end well within
the 5-minute / 16 GB CPU budget on the full 100K pool, so it reproduces inside
the Stage-3 sandbox container.

Output columns (validator-exact): candidate_id,rank,score,reasoning
- exactly 100 data rows, ranks 1..100 unique
- score non-increasing with rank
- score ties broken by candidate_id ascending
"""
from __future__ import annotations
import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from challenge.reasoning import reasoning          # noqa: E402
from challenge.scoring import score_candidate       # noqa: E402

TOP_N = 100


def load_candidates(path):
    with open(path, "r", encoding="utf-8") as f:
        # JSON Lines (the released candidates.jsonl). Fall back to a JSON array
        # (e.g. sample_candidates.json) so the same command works on both.
        head = f.read(1)
        f.seek(0)
        if head == "[":
            yield from json.load(f)
            return
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def rank(candidates):
    scored = []
    for c in candidates:
        try:
            score, facts = score_candidate(c)
        except Exception:
            # never let one malformed record kill a 100K run
            score, facts = 0.0, None
        # Round to the 4 decimals we actually emit BEFORE sorting, so the
        # displayed score and the ordering agree. Equal displayed scores then
        # always carry candidate_id ascending (the validator's tie-break rule).
        scored.append((round(score, 4), c["candidate_id"], c, facts))

    scored.sort(key=lambda x: (-x[0], x[1]))
    return scored[:TOP_N]


def write_csv(top, out_path):
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["candidate_id", "rank", "score", "reasoning"])
        for i, (score, cid, c, facts) in enumerate(top, 1):
            text = reasoning(facts) if facts else "Adjacent profile; filler."
            w.writerow([cid, i, f"{score:.4f}", text])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", default="candidates.jsonl")
    ap.add_argument("--out", default="submission.csv")
    args = ap.parse_args()

    t0 = time.time()
    cands = list(load_candidates(args.candidates))
    top = rank(cands)
    write_csv(top, args.out)
    dt = time.time() - t0
    print(f"Ranked {len(cands)} candidates -> top {len(top)} "
          f"written to {args.out} in {dt:.1f}s")
    if top:
        print("Top 5:")
        for i, (s, cid, c, _) in enumerate(top[:5], 1):
            print(f"  {i}. {cid}  {s:.4f}  "
                  f"{c['profile'].get('current_title')}  "
                  f"({c['profile'].get('years_of_experience')}y, "
                  f"{c['profile'].get('country')})")


if __name__ == "__main__":
    main()
