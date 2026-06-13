"""
Deterministic per-candidate scoring. Pure stdlib.

final = (w_role*role + w_domain*domain + w_exp*exp + w_company*company
         + w_location*location)
        * title_chaser_factor
        * behavioral_multiplier        # [0.78 .. 1.10], modifies not decides
        * honeypot_factor              # hard-suppress non-engineering traps

Returns the score plus the component breakdown and grounded "facts" used to
write the reasoning string.
"""
from __future__ import annotations
import datetime as _dt

from . import jd_target as T

# Fixed reference date (dataset activity tops out mid-2026). Hardcoded so the
# ranking is deterministic and independent of the wall clock / Docker date.
REFERENCE_DATE = _dt.date(2026, 6, 12)


def _lower(s):
    return (s or "").lower()


def _first_tier(title_l):
    for base, keywords in T.ROLE_TIERS:
        for kw in keywords:
            if kw in title_l:
                return base
    return 0.30  # unknown title: mild engineering-adjacent default


def _is_tier_a(title_l):
    return any(kw in title_l for kw in T.ROLE_TIERS[0][1])


# ----------------------------------------------------------------- role -----

def role_fit(c):
    prof = c["profile"]
    cur = _lower(prof.get("current_title"))
    base = _first_tier(cur)

    hist = c.get("career_history", []) or []
    ai_months = 0
    best_hist = 0.0
    for role in hist:
        tl = _lower(role.get("title"))
        if _is_tier_a(tl):
            ai_months += role.get("duration_months", 0) or 0
        best_hist = max(best_hist, _first_tier(tl))

    # Someone currently in an adjacent role but with real AI history still counts.
    role_score = max(base, 0.85 * best_hist)

    if any(h in cur for h in T.JUNIOR_TITLE_HINTS):
        role_score *= 0.75
    if any(h in cur for h in T.SENIOR_TITLE_HINTS) and role_score >= 0.6:
        role_score = min(1.0, role_score + 0.05)

    return role_score, ai_months


# --------------------------------------------------------------- domain -----

def domain_fit(c):
    parts = [c["profile"].get("summary", "")]
    for role in c.get("career_history", []) or []:
        parts.append(role.get("description", ""))
    text = _lower(" ".join(parts))

    # Collapse near-synonyms so reasoning doesn't list "ranking, ranker".
    canon = {"ranker": "ranking", "recommender": "recommendation",
             "recsys": "recommendation", "vector database": "vector search",
             "natural language": "nlp"}

    pos = 0.0
    matched = []
    for term, w in T.POSITIVE_TERMS.items():
        if term in text:
            pos += w
            if w >= 2.0:
                matched.append(canon.get(term.strip(), term.strip()))
    neg = 0.0
    for term, w in T.NEGATIVE_TERMS.items():
        if term in text:
            neg += w  # w is negative

    # earned platform assessments (trustworthy, unlike the noisy skills list)
    assess = c.get("redrob_signals", {}).get("skill_assessment_scores", {}) or {}
    relevant = [v for k, v in assess.items()
                if any(t in k.lower() for t in
                       ("vector", "search", "nlp", "ranking", "retrieval",
                        "recommend", "machine learning", "deep learning"))]
    if relevant:
        pos += (sum(relevant) / len(relevant) / 100.0) * 1.5

    raw = pos + neg
    if raw <= 0:
        return 0.0, []
    score = raw / (raw + 7.0)  # squash to 0..1
    # de-dup, keep order, top 4 distinct matched terms for reasoning
    seen, top = set(), []
    for m in matched:
        if m not in seen:
            seen.add(m)
            top.append(m)
    return score, top[:4]


# ----------------------------------------------------------- experience -----

def experience_fit(c):
    y = c["profile"].get("years_of_experience", 0) or 0
    if T.EXP_IDEAL_LOW <= y <= T.EXP_IDEAL_HIGH:
        return 1.0
    if y < T.EXP_IDEAL_LOW:
        # 1.0 at 5y down to 0.25 at 1y
        return max(0.25, 0.25 + (y - 1.0) * (0.75 / (T.EXP_IDEAL_LOW - 1.0)))
    # above ideal: taper to 0.45 by 16y (JD wants hands-on, not 15y "architect")
    return max(0.45, 1.0 - (y - T.EXP_IDEAL_HIGH) * (0.55 / 7.0))


def title_chaser_factor(c):
    hist = c.get("career_history", []) or []
    if len(hist) >= 4:
        durations = [r.get("duration_months", 0) or 0 for r in hist]
        avg = sum(durations) / len(durations)
        if avg < 18:
            return 0.82
    return 1.0


# -------------------------------------------------------------- company -----

def company_fit(c):
    companies = [_lower(c["profile"].get("current_company"))]
    for role in c.get("career_history", []) or []:
        companies.append(_lower(role.get("company")))
    companies = [x for x in companies if x]
    if not companies:
        return 0.6, False

    def is_consulting(name):
        return any(f in name for f in T.CONSULTING_FIRMS)

    consult = sum(1 for x in companies if is_consulting(x))
    frac = consult / len(companies)
    current_consult = is_consulting(companies[0])

    if frac >= 0.99:
        return 0.15, True            # services-only career
    if current_consult:
        return 0.35, True
    if frac > 0:
        return 0.5, True
    return 0.65, False               # product / neutral


# ------------------------------------------------------------- location -----

def location_fit(c):
    prof = c["profile"]
    country = _lower(prof.get("country"))
    loc = _lower(prof.get("location"))
    relocate = c.get("redrob_signals", {}).get("willing_to_relocate", False)

    if "india" in country:
        tier1 = any(city in loc for city in T.TIER1_CITIES)
        score = 1.0 if tier1 else 0.7
        if not tier1 and relocate:
            score = 0.85
        note = "Tier-1 India" if tier1 else ("India, open to relocate"
                                             if relocate else "India")
        return score, note
    # outside India — no visa sponsorship
    if relocate:
        return 0.40, f"{prof.get('country')} (relocate)"
    return 0.22, f"{prof.get('country')} (no sponsorship)"


# ----------------------------------------------------------- behavioral -----

def _days_since(date_str):
    try:
        d = _dt.date.fromisoformat(date_str)
        return (REFERENCE_DATE - d).days
    except Exception:
        return 365


def behavioral(c, is_engineer):
    s = c.get("redrob_signals", {})

    active_days = _days_since(s.get("last_active_date", ""))
    activity = 1.0 if active_days <= 30 else max(
        0.0, 1.0 - (active_days - 30) / 150.0)

    response = float(s.get("recruiter_response_rate", 0) or 0)
    open_flag = 1.0 if s.get("open_to_work_flag") else 0.4
    interview = float(s.get("interview_completion_rate", 0) or 0)

    notice = s.get("notice_period_days", 90) or 90
    avail = 1.0 if notice <= 30 else max(0.3, 1.0 - (notice - 30) / 120.0)

    verified = sum([bool(s.get("verified_email")),
                    bool(s.get("verified_phone")),
                    bool(s.get("linkedin_connected"))]) / 3.0

    gh = s.get("github_activity_score", -1)
    github = (gh / 100.0) if (is_engineer and gh is not None and gh >= 0) else 0.5

    engagement = (0.26 * activity + 0.22 * response + 0.14 * open_flag
                  + 0.12 * interview + 0.12 * avail + 0.07 * verified
                  + 0.07 * github)
    multiplier = 0.78 + 0.32 * engagement

    notes = {
        "response": response,
        "open_to_work": bool(s.get("open_to_work_flag")),
        "active_days": active_days,
        "notice": notice,
    }
    return multiplier, engagement, notes


# --------------------------------------------------------------- combine ----

def score_candidate(c):
    role, ai_months = role_fit(c)
    domain, top_terms = domain_fit(c)
    exp = experience_fit(c)
    comp, consulting = company_fit(c)
    loc, loc_note = location_fit(c)

    base = (T.WEIGHTS["role"] * role
            + T.WEIGHTS["domain"] * domain
            + T.WEIGHTS["experience"] * exp
            + T.WEIGHTS["company"] * comp
            + T.WEIGHTS["location"] * loc)

    is_engineer = role >= 0.6
    mult, engagement, notes = behavioral(c, is_engineer)
    chaser = title_chaser_factor(c)

    # Hard honeypot gate: non-engineering roles (the planted traps) can never
    # ride behavioral signals into the shortlist.
    honeypot = 0.15 if role < 0.10 else 1.0

    final = base * chaser * mult * honeypot
    final = max(0.0, min(1.0, final))

    facts = {
        "title": c["profile"].get("current_title", ""),
        "years": c["profile"].get("years_of_experience", 0),
        "ai_years": round(ai_months / 12.0, 1),
        "top_terms": top_terms,
        "loc_note": loc_note,
        "consulting": consulting,
        "chaser": chaser < 1.0,
        "engagement": engagement,
        **notes,
        "components": {"role": role, "domain": domain, "exp": exp,
                       "company": comp, "location": loc},
    }
    return final, facts
