"""
Candidate A-vs-B comparison. Fully deterministic -- no LLM.

Consumes two scored-result dicts (the output of ranking.score_candidate) and
produces a feature-by-feature table plus a verdict. High demo impact, zero
network dependency.
"""
from __future__ import annotations

# Rows compared, in display order. (key, label, higher_is_better)
_FEATURES = [
    ("final", "Final score", True),
    ("semantic", "Semantic match", True),
    ("skill", "Skill coverage", True),
    ("experience", "Experience alignment", True),
    ("education", "Education", True),
]


def _winner(a_val, b_val, name_a, name_b) -> str:
    if a_val > b_val:
        return name_a
    if b_val > a_val:
        return name_b
    return "tie"


def compare(a: dict, b: dict) -> dict:
    """Return {"a","b","table","verdict"} comparing two scored results."""
    name_a, name_b = a["name"], b["name"]

    table = []
    for key, label, _ in _FEATURES:
        table.append({
            "feature": label,
            "a": str(a[key]),
            "b": str(b[key]),
            "winner": _winner(a[key], b[key], name_a, name_b),
        })

    # Skill detail rows (string sets, not numeric -> winner by count of matches)
    table.append({
        "feature": "Matched skills",
        "a": ", ".join(a["matched"]) or "—",
        "b": ", ".join(b["matched"]) or "—",
        "winner": _winner(len(a["matched"]), len(b["matched"]), name_a, name_b),
    })
    table.append({
        "feature": "Missing skills",
        "a": ", ".join(a["missing"]) or "—",
        "b": ", ".join(b["missing"]) or "—",
        # fewer missing is better -> invert
        "winner": _winner(len(b["missing"]), len(a["missing"]), name_a, name_b),
    })

    # Verdict: decided by final score, with a specific reason.
    if a["final"] == b["final"]:
        verdict = (f"{name_a} and {name_b} are evenly matched "
                   f"(both {a['final']}). Tie-break on interview signal.")
    else:
        lead, trail = (a, b) if a["final"] > b["final"] else (b, a)
        reasons = []
        for key, label, _ in _FEATURES[1:]:
            if lead[key] > trail[key]:
                reasons.append(label.lower())
        why = (" — stronger on " + ", ".join(reasons)) if reasons else ""
        verdict = (f"{lead['name']} is the stronger fit ({lead['final']} vs "
                   f"{trail['final']}){why}.")

    return {"a": a, "b": b, "table": table, "verdict": verdict}
