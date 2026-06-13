"""
Resume Parser. Extract text -> LLM normalize -> CandidateProfile dict.
Schema is FROZEN (ranking.py depends on it):
  name, skills[], total_experience_years, highest_education, chunks[]

`chunks` are the evidence units (role bullets + projects) that get embedded and
become the cited spans in explanations.
"""
from __future__ import annotations
import json
from pathlib import Path
from . import cache
from .skills import normalize_skill

RESUME_PROMPT = """You are a resume parser. Convert this resume into JSON.
Return ONLY valid JSON, no markdown, no commentary.

Rules:
- Normalize skills to lowercase canonical form ("Amazon Web Services" -> "aws").
- Compute total_experience_years from role DATES, not self-claims. "present" = today.
- highest_education: none|diploma|bachelor|master|phd.
- chunks[] = each role bullet and each project, verbatim and concise. These are
  the evidence we cite later, so keep them specific.
- Do NOT invent skills or experience not in the text.

Schema:
{
  "name": str,
  "skills": [str],
  "total_experience_years": number,
  "highest_education": str,
  "chunks": [str]
}

RESUME:
"""


def extract_text(path: str) -> str:
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        from pypdf import PdfReader  # lazy
        return "\n".join((page.extract_text() or "") for page in PdfReader(str(p)).pages)
    if p.suffix.lower() == ".docx":
        import docx  # lazy
        return "\n".join(par.text for par in docx.Document(str(p)).paragraphs)
    return p.read_text(encoding="utf-8")


def _llm(prompt: str) -> str:
    """Swap this for your provider. Groq (OpenAI-compatible) shown; reads key from env."""
    import os
    from groq import Groq  # lazy import
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    msg = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.choices[0].message.content


def parse_resume(path: str) -> dict:
    text = extract_text(path)
    cached = cache.get("resume", text)
    if cached is not None:
        return cached
    raw = _llm(RESUME_PROMPT + text).strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1].lstrip("json").strip()
    prof = json.loads(raw)
    prof["skills"] = [normalize_skill(s) for s in prof.get("skills", [])]
    cache.put("resume", text, prof)
    return prof
