"""
Embedding service.

Production path: SentenceTransformer ('all-MiniLM-L6-v2' or 'bge-small-en-v1.5').
Offline path:    SimpleEmbedder, a deterministic hashing bag-of-words vectorizer
                 with NO model download. It is good enough to sanity-check the
                 ranking PIPELINE and ORDERING without a network or GPU, which is
                 exactly what the golden test needs.

get_embedder() returns the real model if available, else the fallback. Your
ranking code never knows the difference -- both expose .encode(list[str]).

NOTE ON FAISS: for 3-50 candidates you do NOT need FAISS. Scoring one candidate
is just cosine of each requirement against that candidate's own chunks (a tiny
numpy op). FAISS earns its place only when you pre-index a large pool and search
it. Keep it out of the critical path until you actually have scale.
"""
from __future__ import annotations
import hashlib
import numpy as np


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


class SimpleEmbedder:
    """Deterministic, dependency-light embedder. Hashes tokens into D buckets."""

    def __init__(self, dim: int = 512):
        self.dim = dim

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype=np.float32)
        for tok in text.lower().split():
            tok = "".join(ch for ch in tok if ch.isalnum())
            if not tok:
                continue
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            v[h % self.dim] += 1.0
        n = np.linalg.norm(v)
        return v / n if n else v

    def encode(self, texts):
        return np.vstack([self._vec(t) for t in texts])


class STEmbedder:
    """Real semantic embeddings. Imported lazily so this file loads anywhere."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer  # lazy
        self.model = SentenceTransformer(model_name)

    def encode(self, texts):
        return np.asarray(self.model.encode(list(texts)))


def get_embedder():
    """Real model if installed, else the offline fallback."""
    try:
        return STEmbedder()
    except Exception:
        return SimpleEmbedder()
