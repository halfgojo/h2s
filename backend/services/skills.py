"""
Skill canonicalization + relatedness.

Two jobs:
1. normalize_skill()  -> collapse variants ("ReactJS", "react.js") to one token.
   This is the single most important consistency fix: the LLM parser WILL emit
   "Python" for one resume and "python" / "Python 3" for another. Run EVERY
   extracted skill (JD side and resume side) through normalize_skill() so the
   matching layer compares apples to apples.
2. RELATED_SKILLS -> award partial credit when a candidate has a close cousin of
   a required skill (aws ~ azure ~ gcp). This is what makes the ranker feel like
   it "understands" rather than string-matches.
"""

# Canonical forms. Keys are the messy variants, values are the one true token.
#
# Deliberately NOT merged here (see RELATED_SKILLS / partial credit instead of
# full normalization for these — merging would conflate distinct skills):
#   - "react" vs "react native"   (web vs mobile, different skillset)
#   - "javascript" vs "typescript" (related but distinct; see RELATED_SKILLS)
#   - "angular" vs "angularjs"     (different framework generations)
#   - "sql" vs "postgres"/"mysql"  ("sql" is generic; don't collapse into one engine)
#   - "azure" vs "azure devops"    (cloud platform vs CI/CD tool)
#   - "git" vs "github"            (VCS vs hosting platform)
#   - "c" / "c++" / "c#"           (distinct languages — exact-match only, never prefix)
SKILL_MAP = {
    # frontend
    "reactjs": "react",
    "react.js": "react",
    "react js": "react",
    "vue.js": "vue",
    "vuejs": "vue",
    "vue js": "vue",
    "next.js": "nextjs",
    "next js": "nextjs",
    "html5": "html",
    "css3": "css",

    # backend / API
    "node.js": "nodejs",
    "node js": "nodejs",
    "express.js": "express",
    "express js": "express",
    "django rest framework": "rest",
    "drf": "rest",
    "rest api": "rest",
    "rest apis": "rest",
    "restful api": "rest",
    "restful apis": "rest",
    "graphql api": "graphql",

    # cloud
    "amazon web services": "aws",
    "aws cloud": "aws",
    "google cloud platform": "gcp",
    "google cloud": "gcp",
    "ms azure": "azure",
    "microsoft azure": "azure",

    # databases
    "postgresql": "postgres",
    "postgre sql": "postgres",
    "mongo": "mongodb",
    "mongo db": "mongodb",
    "mysql db": "mysql",

    # devops
    "k8s": "kubernetes",

    # ML / data
    "tensorflow 2": "tensorflow",
    "py torch": "pytorch",
    "scikit learn": "scikit-learn",
    "sklearn": "scikit-learn",

    # languages
    "golang": "go",
    "go lang": "go",
    "c sharp": "csharp",
    "c#": "csharp",
    "dot net": "dotnet",
    ".net": "dotnet",
}


def normalize_skill(skill: str) -> str:
    """Lowercase, strip, and map known aliases to a canonical token."""
    s = " ".join(skill.strip().lower().split())
    return SKILL_MAP.get(s, s)


# Symmetric relatedness. If a required skill is missing exactly, a candidate who
# has any skill in this set gets PARTIAL credit (see ranking._skill_score).
RELATED_SKILLS = {
    "aws": {"azure", "gcp"},
    "azure": {"aws", "gcp"},
    "gcp": {"aws", "azure"},
    "django": {"flask", "fastapi"},
    "flask": {"django", "fastapi"},
    "fastapi": {"django", "flask"},
    "tensorflow": {"pytorch", "keras"},
    "pytorch": {"tensorflow", "keras"},
    "keras": {"tensorflow", "pytorch"},
    "postgres": {"mysql", "mariadb"},
    "mysql": {"postgres", "mariadb"},
    "react": {"vue", "angular"},
    "vue": {"react", "angular"},
    "angular": {"react", "vue"},
    "javascript": {"typescript"},
    "typescript": {"javascript"},
}

PARTIAL_CREDIT = 0.5  # how much a related-but-not-exact skill is worth


def related_to(required: str, candidate_skills) -> bool:
    """True if the candidate has any skill related to `required`."""
    cousins = RELATED_SKILLS.get(required, set())
    return any(c in cousins for c in candidate_skills)
