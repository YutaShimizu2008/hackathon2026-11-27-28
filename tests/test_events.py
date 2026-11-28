"""events（実際に鳴らす音の並び）のテスト

活動性が低い → 分散和音、中くらい → 和音を伸ばす、高い → 拍ごとに刻む。
どの弾き方でも、コード名どおりの音だけが、そのコードの時間の中で鳴ること。
"""
from fastapi.testclient import TestClient

from engine import build_response
from main import app
from test_engine import ALL_RESULTS, parse_chord, with_traits

EPS = 0.002

CALM = with_traits(extraversion="low", agreeableness="high")      # 活動性 0.05
MIDDLE = with_traits()                                            # 活動性 0.5
LIVELY = with_traits(extraversion="high", agreeableness="low")    # 活動性 0.95


def events_of(r, i):
    return [e for e in r["events"] if e["index"] == i]


def chord_end(note):
    return note["time"] + note["duration"]


# ---------- どんな入力でも ----------

def test_events_cover_every_chord_in_order():
    for r in ALL_RESULTS:
        ev = r["events"]
        assert [e["time"] for e in ev] == sorted(e["time"] for e in ev)
        assert [e["index"] for e in ev] == sorted(e["index"] for e in ev)
        assert {e["index"] for e in ev} == set(range(len(r["chords"])))


def test_events_match_chord_names():
    # 受け入れ条件: コード名と実際の音が一致する（events で鳴らしても）
    for r in ALL_RESULTS:
        for i, (name, note) in enumerate(zip(r["chords"], r["notes"])):
            root, pcs = parse_chord(name)
            ev = events_of(r, i)
            played = {m % 12 for e in ev for m in e["midi"]}
            assert played == pcs, f"{name} なのに {sorted(played)} が鳴る"
            assert min(m for e in ev for m in e["midi"]) % 12 == root, f"{name} の一番下が根音じゃない"
            for e in ev:
                assert set(e["midi"]) <= set(note["midi"]), f"{name} の音の高さが notes と違う"


def test_events_stay_inside_their_chord():
    for r in ALL_RESULTS:
        for i, note in enumerate(r["notes"]):
            for e in events_of(r, i):
                assert note["time"] - EPS <= e["time"]
                assert e["time"] + e["duration"] <= chord_end(note) + EPS
                assert e["duration"] > 0
                assert 0 < e["velocity"] <= 1
                assert e["midi"]


def test_last_chord_rings_until_the_end():
    for r in ALL_RESULTS:
        last = len(r["notes"]) - 1
        end = max(e["time"] + e["duration"] for e in events_of(r, last))
        assert abs(end - chord_end(r["notes"][last])) <= EPS


# ---------- 活動性で弾き方が変わる ----------

def test_calm_person_gets_arpeggio():
    for s in range(10):
        r = build_response(CALM, seed=s)
        eighth = 30 / r["tempo"]
        for i, note in enumerate(r["notes"][:-1]):
            ev = events_of(r, i)
            assert all(len(e["midi"]) == 1 for e in ev), "分散和音なのに同時に鳴っている"
            assert len({e["time"] for e in ev}) == len(ev)
            assert len(ev) == round(note["duration"] / eighth), "8分音符で並んでいない"
            assert ev[0]["midi"][0] == note["midi"][0], "最初に低音（根音）を鳴らす"


def test_calm_person_ends_with_a_rolled_chord():
    for s in range(10):
        r = build_response(CALM, seed=s)
        last = len(r["notes"]) - 1
        ev = events_of(r, last)
        assert [e["midi"][0] for e in ev] == sorted(r["notes"][last]["midi"]), "下から1回ずつ鳴らす"


def test_middle_person_gets_held_chords():
    for s in range(10):
        r = build_response(MIDDLE, seed=s)
        assert [(e["time"], e["duration"], e["midi"]) for e in r["events"]] == \
            [(n["time"], n["duration"], n["midi"]) for n in r["notes"]]


def test_lively_person_gets_a_beat():
    for s in range(10):
        r = build_response(LIVELY, seed=s)
        beat = 60 / r["tempo"]
        for i, (name, note) in enumerate(zip(r["chords"][:-1], r["notes"][:-1])):
            ev = events_of(r, i)
            assert len(ev) == round(note["duration"] / beat), "拍ごとに刻んでいない"
            for a, b in zip(ev, ev[1:]):
                assert abs(b["time"] - a["time"] - beat) <= EPS
            assert all(e["midi"] == note["midi"] for e in ev), "毎拍コード全体を鳴らす"
            assert all(ev[0]["velocity"] > e["velocity"] for e in ev[1:]), "1拍目を強く"
        assert len(events_of(r, len(r["notes"]) - 1)) == 1, "最後の和音は1回鳴らして伸ばす"


def test_calmer_button_gives_arpeggio():
    for a in (MIDDLE, LIVELY):
        for s in range(5):
            r = build_response(a, seed=s, adjust="calmer")
            assert all(len(e["midi"]) == 1 for e in r["events"])


# ---------- 再現性 ----------

def test_same_seed_gives_same_events():
    for a in (CALM, MIDDLE, LIVELY):
        for adj in (None, "brighter", "calmer"):
            assert build_response(a, seed=11, adjust=adj)["events"] == \
                build_response(a, seed=11, adjust=adj)["events"]


def test_api_returns_events():
    body = TestClient(app).post("/api/generate", json={"answers": CALM, "seed": 1}).json()
    assert body["events"] and set(body["events"][0]) == {"time", "duration", "midi", "velocity", "index"}
