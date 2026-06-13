"""
Disk-backed LLM cache. Keyed by a hash of the INPUT (JD text / résumé text),
so re-running the same JD or résumé never re-hits the LLM. This is what makes
a live demo flake-proof: pre-warm once, then everything replays offline even
if the LLM is unavailable or rate-limited.

Transparent to callers: parse_jd / parse_resume check here first and only call
the LLM on a miss. The golden ranking test never touches this (it's LLM-free).
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / ".llm_cache"

# Escape hatch: set TALENT_NO_CACHE=1 to force fresh LLM calls (ignores cache).
_DISABLED = os.environ.get("TALENT_NO_CACHE") == "1"


def _path(namespace: str, text: str) -> Path:
    h = hashlib.sha256(f"{namespace}:{text}".encode("utf-8")).hexdigest()
    return CACHE_DIR / f"{namespace}_{h}.json"


def get(namespace: str, text: str):
    if _DISABLED:
        return None
    p = _path(namespace, text)
    if p.exists():
        return json.loads(p.read_text())
    return None


def put(namespace: str, text: str, value) -> None:
    if _DISABLED:
        return
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _path(namespace, text).write_text(json.dumps(value))


def stats() -> dict:
    if not CACHE_DIR.exists():
        return {"jd": 0, "resume": 0}
    files = list(CACHE_DIR.glob("*.json"))
    return {
        "jd": sum(1 for f in files if f.name.startswith("jd_")),
        "resume": sum(1 for f in files if f.name.startswith("resume_")),
    }
