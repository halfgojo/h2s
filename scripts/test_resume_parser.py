"""
Eyeball test for the resume parser. Needs GROQ_API_KEY in env.

    export GROQ_API_KEY=...
    python scripts/test_resume_parser.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.resume_parser import parse_resume  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "sample_resume.txt"


def main():
    profile = parse_resume(str(DATA))
    print(json.dumps(profile, indent=2))


if __name__ == "__main__":
    main()
