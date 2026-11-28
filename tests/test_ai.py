"""AI層（ai.py）と、それを使った生成のテスト。ネットにはつながず mock と偽物のAIで確かめる。"""
import math
import time

import pytest
from fastapi.testclient import TestClient

import ai
from engine import build_response
from main import app
from test_engine import with_traits

client = TestClient(app)
AXES = ["arousal", "valence", "depth", "stability", "novelty"]
MIDDLE = with_traits()
SAD = with_traits(extraversion="low", emotionalStability="low")


def ok_raw(**deltas):
    return {"deltas": {a: deltas.get(a, 0.0) for a in AXES}, "keywords": ["テスト"]}


class FakeAI:
    """返す値や動きを自由に決められる偽物のAI。呼ばれた回数も数える。"""

    def __init__(self, result=None, error=None, sleep=0.0):
        self.result = result if result is not None else ok_raw(valence=0.1)
        self.error = error
        self.sleep = sleep
        self.calls = 0
        self.name = "fake"

    def interpret_raw(self, text, kind):
        self.calls += 1
        if self.sleep:
            time.sleep(self.sleep)
        if self.error:
            raise self.error
        return self.result


@pytest.fixture
def use_fake(monkeypatch):
    def install(fake):
        monkeypatch.setitem(ai.PROVIDERS, "fake", lambda: fake)
        monkeypatch.setenv("AI_PROVIDER", "fake")
        return fake
    return install


# ---------- mock ----------

def test_default_provider_is_mock(monkeypatch):
    monkeypatch.delenv("AI_PROVIDER")
    assert ai.get_provider().name == "mock"


def test_mock_reads_a_landscape():
    r = ai.interpret("夕方の静かな海", "freeText")
    assert r.keywords == ("夕方", "静か", "海")
    assert r.deltas["depth"] > 0      # 海・夕方 → 深さ+
    assert r.deltas["arousal"] < 0    # 静か → 活動性-
    assert r.deltas["valence"] < 0    # 夕方 → 明るさ-


def test_mock_summer_and_rain():
    summer = ai.interpret("もっと夏っぽく", "instruction")
    assert summer.keywords == ("夏",)
    assert summer.deltas["valence"] > 0 and summer.deltas["arousal"] > 0
    assert ai.interpret("雨の日", "freeText").deltas["valence"] < 0


def test_mock_without_known_words_moves_nothing():
    r = ai.interpret("かっこよく", "instruction")
    assert r.keywords == () and all(v == 0 for v in r.deltas.values())


def test_mock_stays_in_range_with_many_words():
    r = ai.interpret("夏の祭りの夜、にぎやかな街と明るい星空と嵐", "freeText")
    assert len(r.keywords) <= 3
    assert set(r.deltas) == set(AXES)
    assert all(-0.15 <= v <= 0.15 for v in r.deltas.values())


def test_blank_text_is_not_sent_to_ai(use_fake):
    fake = use_fake(FakeAI())
    for text in (None, "", "   ", "\n"):
        assert ai.interpret(text, "freeText") is None
    assert fake.calls == 0


# ---------- おかしな値・失敗・タイムアウト ----------

@pytest.mark.parametrize("raw", [
    ok_raw(valence=0.3),                                          # 範囲外
    ok_raw(depth=-0.2),
    ok_raw(arousal=math.nan),
    ok_raw(arousal=math.inf),
    ok_raw(novelty="0.1"),                                        # 数字じゃない
    ok_raw(stability=True),
    {"deltas": {"valence": 0.1}, "keywords": []},                 # 軸が足りない
    {"deltas": {**ok_raw()["deltas"], "tempo": 0.1}, "keywords": []},  # 知らない軸
    {**ok_raw(), "keywords": ["a", "b", "c", "d"]},               # キーワードが多すぎる
    {**ok_raw(), "keywords": [1]},
    {**ok_raw(), "keywords": ["x" * 21]},
    {**ok_raw(), "keywords": "海"},
    {"keywords": []},
    "valence +0.1",
    0,
    [],
])
def test_strange_values_are_rejected(use_fake, raw):
    use_fake(FakeAI(result=raw))
    assert ai.interpret("海", "freeText") is None


def test_ai_error_gives_none(use_fake):
    use_fake(FakeAI(error=RuntimeError("API down")))
    assert ai.interpret("海", "freeText") is None


def test_slow_ai_times_out(use_fake, monkeypatch):
    monkeypatch.setattr(ai, "TIMEOUT_SEC", 0.05)
    use_fake(FakeAI(sleep=0.5))
    start = time.monotonic()
    assert ai.interpret("海", "freeText") is None
    assert time.monotonic() - start < 0.3, "タイムアウトまで待たずに返る"


def test_unknown_provider_gives_none(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "nothing")
    assert ai.interpret("海", "freeText") is None


# ---------- キャッシュ ----------

def test_same_text_is_asked_only_once(use_fake):
    fake = use_fake(FakeAI())
    a = ai.interpret("夏の海", "freeText")
    b = ai.interpret("  夏の海 ", "freeText")   # 前後の空白は同じ文章として扱う
    assert a == b and fake.calls == 1
    ai.interpret("夏の海", "instruction")          # 使い道が違えば別に聞く
    assert fake.calls == 2


def test_failures_are_not_cached(use_fake):
    fake = use_fake(FakeAI(error=RuntimeError("once")))
    assert ai.interpret("海", "freeText") is None
    fake.error = None
    assert ai.interpret("海", "freeText") is not None


def test_cache_has_a_size_limit():
    c = ai.LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    c.get("a")          # a を使ったので、捨てられるのは b
    c.put("c", 3)
    assert (c.get("a"), c.get("b"), c.get("c")) == (1, None, 3)


# ---------- 回数制限 ----------

def test_rate_limit_blocks_after_the_limit(use_fake, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(ai, "_limiter", ai.RateLimiter(2, clock=lambda: now[0]))
    fake = use_fake(FakeAI())
    assert ai.interpret("一", "freeText") is not None
    assert ai.interpret("一", "freeText") is not None    # キャッシュに当たった分は数えない
    assert ai.interpret("二", "freeText") is not None
    assert ai.interpret("三", "freeText") is None        # 1分に2回まで
    assert ai.interpret("一", "freeText") is not None    # 上限を超えていてもキャッシュは返せる
    assert fake.calls == 2
    now[0] += 61
    assert ai.interpret("三", "freeText") is not None    # 1分たてばまた呼べる


def test_rate_limit_comes_from_env(monkeypatch):
    monkeypatch.setenv("AI_RATE_LIMIT_PER_MIN", "3")
    assert ai.rate_limit_from_env() == 3
    monkeypatch.setenv("AI_RATE_LIMIT_PER_MIN", "abc")
    assert ai.rate_limit_from_env() == ai.DEFAULT_RATE_LIMIT_PER_MIN


# ---------- 生成への反映 ----------

def test_free_text_changes_the_axes():
    base = build_response(MIDDLE, seed=1)
    r = build_response(MIDDLE, "夕方の静かな海", seed=1)
    assert r["usedAI"] is True
    assert r["musicFeatures"]["depth"] > base["musicFeatures"]["depth"]
    assert r["musicFeatures"]["arousal"] < base["musicFeatures"]["arousal"]
    assert r["ai"]["freeText"]["keywords"] == ["夕方", "静か", "海"]
    assert r["ai"]["instruction"] is None


def test_instruction_changes_the_axes():
    base = build_response(MIDDLE, seed=1)
    r = build_response(MIDDLE, seed=1, instruction="もっと夏っぽく")
    assert r["usedAI"] is True
    assert r["musicFeatures"]["valence"] > base["musicFeatures"]["valence"]
    assert r["tempo"] > base["tempo"]
    assert r["ai"]["instruction"]["keywords"] == ["夏"]


def test_text_numbers_are_in_the_response():
    r = build_response(MIDDLE, "海", seed=1, instruction="雨")
    for part in ("freeText", "instruction"):
        assert set(r["ai"][part]) == {"deltas", "keywords"}
        assert set(r["ai"][part]["deltas"]) == set(AXES)


def test_buttons_are_applied_after_the_text():
    # 一言で暗くしても「もっと明るく」は必ず長調、一言でにぎやかにしても「もっと穏やかに」は必ずゆったり
    for s in range(10):
        assert build_response(SAD, "雨の夜", seed=s, adjust="brighter", instruction="切ない雨")["mode"] == "major"
        r = build_response(MIDDLE, seed=s, adjust="calmer", instruction="にぎやかな夏祭り")
        assert r["musicFeatures"]["arousal"] <= 0.4


def test_every_button_still_changes_the_sound_with_text():
    for s in range(5):
        base = build_response(MIDDLE, "夕方の海", seed=s, instruction="もっと夏っぽく")
        for adj in ("brighter", "surprising", "calmer"):
            changed = build_response(MIDDLE, "夕方の海", seed=s, adjust=adj, instruction="もっと夏っぽく")
            assert (changed["notes"], changed["tempo"]) != (base["notes"], base["tempo"])


def test_contributions_show_the_text_rows():
    r = build_response(MIDDLE, "海", seed=1, instruction="もっと夏っぽく")
    rows = {m["axis"]: m["contributions"] for m in r["musicReasons"]}
    assert {"trait": "freeText", "label": "自由記述", "delta": 0.1} in rows["depth"]
    assert {"trait": "instruction", "label": "あなたの一言", "delta": 0.1} in rows["valence"]
    assert all(row["trait"] != "freeText" for row in rows["valence"]), "動かしていない軸には出さない"
    for m in r["musicReasons"]:
        assert all(set(row) == {"trait", "label", "delta"} for row in m["contributions"])
        # value = 0.5 + 内訳の合計 + ボタン（0〜1からはみ出さない範囲で）
        assert m["value"] == pytest.approx(0.5 + sum(row["delta"] for row in m["contributions"]) + m["adjust"], abs=0.002)


def test_text_rows_show_how_much_the_axis_really_moved():
    lively = with_traits(extraversion="high", agreeableness="low")   # 活動性 0.95
    r = build_response(lively, seed=1, instruction="にぎやかな夏祭り")
    rows = next(m for m in r["musicReasons"] if m["axis"] == "arousal")["contributions"]
    assert {"trait": "instruction", "label": "あなたの一言", "delta": 0.05} in rows  # 1.0 で止まる


def test_ai_failure_gives_the_rule_only_result(use_fake):
    use_fake(FakeAI(error=TimeoutError()))
    for adj in (None, "brighter"):
        r = build_response(MIDDLE, "夕方の海", seed=4, adjust=adj, instruction="夏っぽく")
        assert r == build_response(MIDDLE, seed=4, adjust=adj)
        assert r["usedAI"] is False and r["ai"] == {"freeText": None, "instruction": None}


def test_only_the_failed_part_is_dropped(use_fake):
    fake = use_fake(FakeAI(result=ok_raw(valence=0.1)))
    first = build_response(MIDDLE, "海", seed=4)
    fake.error = RuntimeError()
    r = build_response(MIDDLE, "海", seed=4, instruction="夏")   # 自由記述はキャッシュに当たる
    assert r["usedAI"] is True
    assert r["ai"]["freeText"] == first["ai"]["freeText"] and r["ai"]["instruction"] is None


def test_rate_limit_falls_back_to_rules(monkeypatch):
    monkeypatch.setattr(ai, "_limiter", ai.RateLimiter(0))
    r = build_response(MIDDLE, "海", seed=2)
    assert r["usedAI"] is False and r == build_response(MIDDLE, seed=2)


def test_given_numbers_are_used_without_calling_ai(use_fake):
    first = build_response(MIDDLE, "夕方の海", seed=8, adjust="surprising", instruction="もっと夏っぽく")
    fake = use_fake(FakeAI(error=AssertionError("AIを呼んではいけない")))
    again = build_response(MIDDLE, "夕方の海", seed=8, adjust="surprising", instruction="もっと夏っぽく",
                           ai_given=first["ai"])
    shared = build_response(MIDDLE, seed=8, adjust="surprising", ai_given=first["ai"])  # 文章なしでも再現
    assert again == first and shared == first
    assert fake.calls == 0


def test_given_numbers_for_one_part_only(use_fake):
    first = build_response(MIDDLE, "海", seed=8)
    fake = use_fake(FakeAI(result=ok_raw(arousal=0.1)))
    r = build_response(MIDDLE, "海", seed=8, instruction="何か", ai_given={"freeText": first["ai"]["freeText"]})
    assert r["ai"]["freeText"] == first["ai"]["freeText"]
    assert r["ai"]["instruction"]["deltas"]["arousal"] == 0.1
    assert fake.calls == 1, "自由記述は受け取った数字を使い、一言だけAIに聞く"


def test_same_input_gives_same_result_with_text():
    a = build_response(MIDDLE, "夕方の海", seed=5, instruction="雨")
    assert a == build_response(MIDDLE, "夕方の海", seed=5, instruction="雨")


# ---------- API ----------

def test_api_round_trip_with_numbers():
    body = {"answers": MIDDLE, "freeText": "夕方の静かな海", "seed": 3, "instruction": "もっと夏っぽく"}
    first = client.post("/api/generate", json=body).json()
    shared = client.post("/api/generate", json={"answers": MIDDLE, "seed": 3, "ai": first["ai"]}).json()
    assert first["usedAI"] is True
    assert shared == first


@pytest.mark.parametrize("extra", [
    {"instruction": "あ" * 101},
    {"ai": {"freeText": {"deltas": {a: 0.2 for a in AXES}, "keywords": []}}},
    {"ai": {"freeText": {"deltas": {a: 0.0 for a in AXES[:4]}, "keywords": []}}},
    {"ai": {"freeText": {"deltas": {**{a: 0.0 for a in AXES}, "tempo": 0.1}, "keywords": []}}},
    {"ai": {"instruction": {"deltas": {a: 0.0 for a in AXES}, "keywords": ["a", "b", "c", "d"]}}},
    {"ai": {"instruction": {"deltas": {a: 0.0 for a in AXES}, "keywords": ["x" * 21]}}},
    {"ai": {"other": None}},
])
def test_api_rejects_bad_text_fields(extra):
    r = client.post("/api/generate", json={"answers": MIDDLE, **extra})
    assert r.status_code == 422


def test_api_accepts_100_characters():
    r = client.post("/api/generate", json={"answers": MIDDLE, "instruction": "あ" * 100})
    assert r.status_code == 200
