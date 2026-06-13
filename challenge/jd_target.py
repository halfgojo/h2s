"""
The released JD encoded as a deterministic target, derived offline by reading
job_description.docx (allowed pre-computation — it's a single fixed JD).

Role: Senior AI Engineer — Founding Team @ Redrob (Series A, talent-intelligence).
Ideal: 6-8 yrs total, 4-5 in applied ML/AI at PRODUCT companies; shipped an
end-to-end ranking / search / recommendation system at scale; strong on
embeddings retrieval, vector search, Python, and ranking evaluation
(NDCG/MRR/MAP); based in / willing to relocate to an Indian Tier-1 city.

Explicit traps / negatives from the JD itself:
- keyword-stuffers (AI skills listed, non-engineering role)
- title-chasers (job-hops every ~1.5 yrs)
- consulting-only careers (TCS/Infosys/Wipro/Accenture/Cognizant/Capgemini/…)
- pure research / academic without production
- "LangChain-calls-OpenAI" framework-only recent experience
- computer-vision / speech / robotics without NLP/IR
- outside India (no visa sponsorship)
"""

# --- role tiers: best-matching title keyword -> base relevance (0..1) --------
# Order matters: most specific / strongest first (first hit wins).
ROLE_TIERS = [
    # Tier A — directly the role (retrieval / ranking / NLP / applied ML)
    (1.00, ["recommendation systems", "search engineer", "nlp engineer",
            "applied scientist", "applied ml", "ml engineer",
            "machine learning engineer", "ai engineer", "ai research",
            "data scientist", "software engineer (ml)", "ai specialist"]),
    # Tier B — strong engineering adjacency that can own a ranking system
    (0.62, ["data engineer", "analytics engineer", "backend engineer",
            "software engineer", "search", "platform engineer"]),
    # Tier C — technical but off-target for an AI ranking role
    (0.32, ["full stack", "cloud engineer", "devops", "data analyst",
            "frontend", "mobile developer", "java developer", ".net developer",
            "qa engineer"]),
    # Tier D — computer vision/speech without NLP is a JD negative; low base
    (0.22, ["computer vision", "speech", "robotics"]),
    # Tier E — non-engineering honeypots: explicitly the planted trap -> ~0
    (0.02, ["hr manager", "sales", "marketing", "accountant", "mechanical",
            "civil", "graphic", "content writer", "customer support",
            "operations manager", "project manager", "business analyst"]),
]

SENIOR_TITLE_HINTS = ["senior", "staff", "lead", "principal"]
JUNIOR_TITLE_HINTS = ["junior", "intern", "trainee", "associate"]

# --- free-text lexicons (matched against summary + role descriptions) --------
POSITIVE_TERMS = {
    # retrieval / ranking / search core (highest value)
    "retrieval": 3.0, "ranking": 3.0, "ranker": 3.0, "embedding": 3.0,
    "vector search": 3.0, "vector database": 2.5, "semantic search": 3.0,
    "information retrieval": 3.0, "recommendation": 2.5, "recommender": 2.5,
    "recsys": 2.5, "search relevance": 3.0, "learning to rank": 3.0,
    "hybrid search": 3.0, "bm25": 2.0, "faiss": 2.0, "pinecone": 2.0,
    "weaviate": 2.0, "qdrant": 2.0, "milvus": 2.0, "elasticsearch": 1.5,
    "opensearch": 1.5,
    # nlp / llm depth
    "nlp": 2.0, "natural language": 2.0, "llm": 1.5, "transformer": 1.8,
    "fine-tun": 1.8, "rag": 1.8, "bert": 1.5, "sentence-transformers": 2.5,
    "bge": 1.5, "e5 ": 1.0,
    # production / scale / eval (JD cares a lot)
    "production": 1.5, "deployed": 1.5, "at scale": 1.5, "real users": 1.5,
    "ndcg": 2.5, "mrr": 2.0, "map@": 2.0, "a/b test": 1.5, "evaluation": 1.2,
    "offline": 0.6, "latency": 1.0, "throughput": 0.8,
    "machine learning": 1.2, "applied ml": 1.5, "ml pipeline": 1.2,
}

NEGATIVE_TERMS = {
    # framework-only / shallow
    "langchain": -2.0, "no-code": -1.5, "tutorial": -1.0,
    # pure research / academic without production
    "phd thesis": -1.5, "purely research": -2.0, "research-only": -2.0,
    "academic research": -1.2, "published papers": -0.5,
    # off-domain primary expertise (JD negative)
    "computer vision": -1.5, "image classification": -1.0, "speech recognition": -1.5,
    "robotics": -1.5, "autonomous driving": -1.5,
}

# Consulting / services firms — JD penalizes services-only careers.
CONSULTING_FIRMS = {
    "tcs", "tata consultancy", "infosys", "wipro", "accenture", "cognizant",
    "capgemini", "tech mahindra", "hcl", "mindtree", "ltimindtree", "lti",
    "mphasis", "hexaware", "birlasoft", "persistent systems",
}

# --- location: JD prefers Indian Tier-1 cities; no visa sponsorship ----------
TIER1_CITIES = {
    "pune", "noida", "bengaluru", "bangalore", "hyderabad", "mumbai", "delhi",
    "new delhi", "gurgaon", "gurugram", "ncr", "chennai", "kolkata",
}

# --- experience band ---------------------------------------------------------
EXP_IDEAL_LOW = 5.0
EXP_IDEAL_HIGH = 9.0

# --- component weights (sum to 1.0). Role fit is intentionally decisive. -----
WEIGHTS = {
    "role": 0.45,
    "domain": 0.25,
    "experience": 0.12,
    "company": 0.08,
    "location": 0.10,
}
