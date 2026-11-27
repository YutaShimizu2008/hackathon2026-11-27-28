from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

SAMPLE_REQUEST = {
    "answers": {f"q{i}": v for i, v in enumerate([4, 5, 2, 2, 3, 4, 4, 3, 2, 5, 4, 3, 3, 3, 3], start=1)},
    "freeText": "夕方の静かな海",
}

REQUIRED_KEYS = [
    "personalityFeatures",
    "musicFeatures",
    "functionalHarmony",
    "chords",
    "tempo",
    "notes",
    "explanation",
    "seed",
]


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_generate_has_required_fields():
    r = client.post("/api/generate", json=SAMPLE_REQUEST)
    assert r.status_code == 200
    body = r.json()
    for key in REQUIRED_KEYS:
        assert key in body, f"{key} がない"
    assert 4 <= len(body["chords"]) <= 8
    assert len(body["chords"]) == len(body["functionalHarmony"]) == len(body["notes"])


def test_seed_is_echoed():
    r = client.post("/api/generate", json={**SAMPLE_REQUEST, "seed": 123})
    assert r.json()["seed"] == 123


def test_rejects_out_of_range_answer():
    r = client.post("/api/generate", json={"answers": {"q1": 6}})
    assert r.status_code == 422


def test_root_serves_page():
    # 画面とAPIを1つのアプリで配信できているか
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_dev_page():
    r = client.get("/dev")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_answers_change_the_result():
    calm = {f"q{i}": 3 for i in range(1, 16)} | {"q4": 1, "q5": 1, "q6": 5}
    loud = {f"q{i}": 3 for i in range(1, 16)} | {"q4": 5, "q5": 5, "q6": 1}
    a = client.post("/api/generate", json={"answers": calm, "seed": 1}).json()
    b = client.post("/api/generate", json={"answers": loud, "seed": 1}).json()
    assert b["tempo"] > a["tempo"]
    assert a["personalityFeatures"]["extraversion"] < b["personalityFeatures"]["extraversion"]


def test_adjust_and_seed_round_trip():
    first = client.post("/api/generate", json=SAMPLE_REQUEST).json()
    again = client.post("/api/generate", json={**SAMPLE_REQUEST, "seed": first["seed"]}).json()
    assert again["chords"] == first["chords"]
    brighter = client.post("/api/generate", json={**SAMPLE_REQUEST, "seed": first["seed"], "adjust": "brighter"}).json()
    assert brighter["musicFeatures"]["valence"] >= first["musicFeatures"]["valence"]


def test_rejects_unknown_adjust():
    r = client.post("/api/generate", json={**SAMPLE_REQUEST, "adjust": "louder"})
    assert r.status_code == 422
