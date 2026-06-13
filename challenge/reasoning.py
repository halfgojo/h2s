"""
Grounded reasoning string per candidate.

Stage-4 manual review penalizes: empty, all-identical, name-templated,
hallucinated (skills not in profile), or rank-contradicting reasoning. So we
only ever state facts we actually computed from the candidate's own profile,
and we vary the sentence by which signals fired.
"""
from __future__ import annotations


def reasoning(facts) -> str:
    bits = []

    # core: role + experience (always present, specific numbers)
    head = f"{facts['title']} with {facts['years']:.1f} yrs"
    if facts["ai_years"] >= 1.0:
        head += f" ({facts['ai_years']:.1f}y in ML/AI roles)"
    bits.append(head)

    # domain strengths — pulled from the candidate's own summary text
    if facts["top_terms"]:
        bits.append("strengths: " + ", ".join(facts["top_terms"]))

    # location / availability
    bits.append(facts["loc_note"])

    # positive engagement signals
    eng = []
    if facts.get("response", 0) >= 0.5:
        eng.append(f"response rate {facts['response']:.2f}")
    if facts.get("open_to_work"):
        eng.append("open to work")
    if eng:
        bits.append(", ".join(eng))

    # concerns (only when real) — keeps reasoning honest and rank-consistent
    concerns = []
    if facts.get("consulting"):
        concerns.append("services-firm background")
    if facts.get("chaser"):
        concerns.append("frequent job changes")
    if facts.get("active_days", 0) > 120:
        concerns.append(f"inactive {facts['active_days']}d")
    if facts.get("notice", 0) > 90:
        concerns.append(f"notice {facts['notice']}d")
    if concerns:
        bits.append("concerns: " + ", ".join(concerns))

    text = "; ".join(bits) + "."
    # keep it tidy for the CSV cell
    return text.replace("\n", " ").strip()
