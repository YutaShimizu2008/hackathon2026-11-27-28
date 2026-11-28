"""freeText も instruction もないときの結果が、保存した出力と完全に同じかを確かめる。

tests/golden/no_ai.json の作り直しの記録:
  1回目  AI層を足す前のコード（commit e990de6）で作成。AI層を足しても結果が変わらないことを確かめた
  2回目  曲の形を「全員8コード・前半は半終止・最後は必ず主和音」に変えたので、新しい仕様で作り直した
保存した後に足した項目は比べない。保存してある項目は1文字も変えない。

意図して出力を変えたときだけ、作り直す:
  PowerShell: $env:UPDATE_GOLDEN = "1"; pytest tests/test_no_ai_regression.py; Remove-Item Env:UPDATE_GOLDEN
"""
import json
import os
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine import build_response
from main import app

GOLDEN = Path(__file__).parent / "golden" / "no_ai.json"

GROUPS = {
    "openness": ("q1", "q2", "q3"), "extraversion": ("q4", "q5", "q6"),
    "conscientiousness": ("q7", "q8", "q9"), "agreeableness": ("q10", "q11", "q12"),
    "emotionalStability": ("q13", "q14", "q15"),
}


def _answers(**levels):
    a = {f"q{i}": 3 for i in range(1, 16)}
    for trait, level in levels.items():
        q1, q2, rev = GROUPS[trait]
        hi = level == "high"
        a[q1] = a[q2] = 5 if hi else 1
        a[rev] = 1 if hi else 5
    return a


PROFILES = [
    _answers(),
    _answers(extraversion="low", agreeableness="high", openness="high", emotionalStability="low"),
    _answers(extraversion="high", emotionalStability="high", agreeableness="low"),
    _answers(conscientiousness="high", openness="low"),
    _answers(openness="high", conscientiousness="low", extraversion="high"),
]
SAMPLE_ANSWERS = {f"q{i}": v for i, v in enumerate([4, 5, 2, 2, 3, 4, 4, 3, 2, 5, 4, 3, 3, 3, 3], start=1)}


def _cases():
    cases = []
    for p in PROFILES:
        for seed in (3, 2026):
            for adjust in (None, "brighter", "surprising", "calmer"):
                cases.append({"via": "engine", "answers": p, "freeText": None, "seed": seed, "adjust": adjust})
    rng = random.Random(42)
    for _ in range(10):
        cases.append({
            "via": "engine",
            "answers": {f"q{i}": rng.randint(1, 5) for i in range(1, 16)},
            "freeText": rng.choice([None, "", "   "]),
            "seed": rng.randint(0, 2**31 - 1),
            "adjust": rng.choice([None, "brighter", "surprising", "calmer"]),
        })
    cases.append({"via": "engine", "answers": {}, "freeText": None, "seed": 0, "adjust": None})
    cases.append({"via": "engine", "answers": {"q1": 5}, "freeText": None, "seed": 1, "adjust": "calmer"})
    # API を通した場合（空の freeText / instruction は「ない」と同じ扱い）
    for body in (
        {"freeText": None},
        {"freeText": ""},
        {"freeText": "   ", "instruction": ""},
        {"instruction": None, "adjust": "brighter"},
        {"instruction": "  ", "adjust": "surprising"},
    ):
        cases.append({"via": "api", "answers": SAMPLE_ANSWERS, "seed": 99, **body})
    return cases


CASES = _cases()
client = TestClient(app)


def _run(case):
    if case["via"] == "api":
        body = {k: v for k, v in case.items() if k != "via"}
        r = client.post("/api/generate", json=body)
        assert r.status_code == 200, r.text
        return r.json()
    res = build_response(case["answers"], case["freeText"], case["seed"], case["adjust"])
    return json.loads(json.dumps(res))  # JSONにしたときと同じ形にそろえる


def _load():
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


if os.environ.get("UPDATE_GOLDEN") == "1":
    GOLDEN.parent.mkdir(exist_ok=True)
    lines = [json.dumps({"case": c, "response": _run(c)}, ensure_ascii=False) for c in CASES]
    GOLDEN.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")


def test_golden_file_matches_cases():
    assert [g["case"] for g in _load()] == CASES


@pytest.mark.parametrize("i", range(len(CASES)))
def test_result_without_text_is_unchanged(i):
    expected = _load()[i]
    actual = _run(expected["case"])
    for key, value in expected["response"].items():
        assert actual[key] == value, f"{key} が変わった: {expected['case']}"
