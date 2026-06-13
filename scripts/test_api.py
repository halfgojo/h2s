"""
GOLDEN API TEST -- offline, deterministic, no network.

Monkeypatches the LLM-backed parsers with the same fixtures
test_ranking.py uses (data/golden_dataset.json), then drives the FastAPI
app through job creation, resume upload, ranking, and results retrieval.
Asserts the same A > B > C invariant, now proven through the HTTP layer.

    python scripts/test_api.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

import backend.api.main as main_module  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "golden_dataset.json"


def main():
    blob = json.loads(DATA.read_text())
    jd, cands, expected = blob["jd"], blob["candidates"], blob["expected_order"]

    # Offline: monkeypatch the LLM-backed parsers with golden fixtures.
    main_module.parse_jd = lambda jd_text: jd
    cand_queue = list(cands)
    main_module.parse_resume = lambda path: cand_queue.pop(0)

    client = TestClient(main_module.app)

    # 1. create job
    r = client.post("/job", json={"jd_text": "irrelevant -- parse_jd is mocked"})
    assert r.status_code == 200, r.text
    job_id = r.json()["job_id"]
    assert r.json()["jd"]["title"] == jd["title"]

    # 2. upload one resume per golden candidate
    for c in cands:
        files = {"file": ("resume.txt", b"irrelevant -- parse_resume is mocked", "text/plain")}
        r = client.post("/resume", data={"job_id": job_id}, files=files)
        assert r.status_code == 200, r.text
        assert r.json()["profile"]["name"] == c["name"]

    # /results before /rank -> 409
    r = client.get("/results", params={"job_id": job_id})
    assert r.status_code == 409, r.text

    # 3. rank
    r = client.post("/rank", json={"job_id": job_id})
    assert r.status_code == 200, r.text
    order = [res["name"] for res in r.json()["results"]]
    assert order == expected, f"API RANK FAILED: got {order}, expected {expected}"

    # 4. results
    r = client.get("/results", params={"job_id": job_id})
    assert r.status_code == 200, r.text
    assert [res["name"] for res in r.json()["results"]] == expected

    # --- Phase 6 differentiators (deterministic paths, no LLM) ---

    # learning-path: golden missing skills (django, aws, python) are all curated,
    # so this never hits the LLM fallback.
    r = client.get("/learning-path", params={"job_id": job_id, "name": "Candidate B"})
    assert r.status_code == 200, r.text
    lp = r.json()
    assert lp["missing"], "Candidate B should have missing skills"
    assert all(item["source"] == "curated" for item in lp["learning_path"]), lp
    assert all(item["resources"] for item in lp["learning_path"]), lp

    # compare: pure, deterministic. A outranks B -> A is the verdict winner.
    r = client.get("/compare", params={"job_id": job_id, "name_a": "Candidate A",
                                        "name_b": "Candidate B"})
    assert r.status_code == 200, r.text
    cmp = r.json()
    assert cmp["table"], "compare table should not be empty"
    assert "Candidate A" in cmp["verdict"], cmp["verdict"]

    # compare with unknown candidate -> 404
    r = client.get("/compare", params={"job_id": job_id, "name_a": "Candidate A",
                                        "name_b": "Nobody"})
    assert r.status_code == 404, r.text

    # differentiator endpoints require ranking first -> 409 on a fresh job
    r3 = client.post("/job", json={"jd_text": "irrelevant -- parse_jd is mocked"})
    fresh_job_id = r3.json()["job_id"]
    r = client.get("/learning-path", params={"job_id": fresh_job_id, "name": "X"})
    assert r.status_code == 409, r.text

    # edge cases
    r = client.post("/rank", json={"job_id": "does-not-exist"})
    assert r.status_code == 404, r.text

    r = client.post("/resume", data={"job_id": "does-not-exist"},
                     files={"file": ("r.txt", b"x", "text/plain")})
    assert r.status_code == 404, r.text

    r = client.post("/resume", data={"job_id": job_id},
                     files={"file": ("r.exe", b"x", "application/octet-stream")})
    assert r.status_code == 400, r.text

    # job with no candidates -> /rank 400
    r2 = client.post("/job", json={"jd_text": "irrelevant -- parse_jd is mocked"})
    empty_job_id = r2.json()["job_id"]
    r = client.post("/rank", json={"job_id": empty_job_id})
    assert r.status_code == 400, r.text

    print("API GOLDEN PASSED: " + " > ".join(order))


if __name__ == "__main__":
    main()
