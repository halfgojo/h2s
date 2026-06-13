"""
Eyeball test for the JD parser. Needs GROQ_API_KEY in env.

    export GROQ_API_KEY=...
    python scripts/test_jd_parser.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.jd_parser import parse_jd  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "demo_jd.txt"


def main():
    jd_text = DATA.read_text()
    spec = parse_jd(jd_text)
    print(json.dumps(spec, indent=2))


if __name__ == "__main__":
    main()
