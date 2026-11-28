"""events（実際に鳴らす音の並び）のテスト

活動性が低い → 分散和音、中くらい → 和音を伸ばす、高い → 拍ごとに刻む。
最後の和音は全員、下から順に鳴らして長く伸ばす。
2拍ごとに切り替わる人（活動性が高い人）は、曲が短くなりすぎないように進行を2回弾いて、2回目で終わる。
どの弾き方でも、コード名どおりの音だけが、そのコードの番のあいだに鳴ること。
"""
from fastapi.testclient import TestClient

from engine import build_response
from main import app
from test_engine import ALL_RESULTS, parse_chord, with_traits

EPS = 0.002

CALM = with_traits(extraversion="low", agreeableness="high")      # 活動性 0.05
MIDDLE = with_traits()                                            # 活動性 0.5
LIVELY = with_traits(extraversion="high", agreeableness="low")    # 活動性 0.95（2拍ごと）


def events_of(r, i):
    return [e for e in r["events"] if e["index"] == i]


def runs(r):
    """events を「同じコードが続くかたまり」に分ける。1つのかたまり = そのコードを1回弾いた分。"""
    out = []
    for e in r["events"]:
        if out and out[-1][0]["index"] == e["index"]:
            out[-1].append(e)
        else:
            out.append([e])
    return out


def end_of(events):
    return max(e["time"] + e["duration"] for e in events)


# ---------- どんな入力でも ----------

def test_events_play_the_progression_in_order():
    for r in ALL_RESULTS:
        ev = r["events"]
        assert [e["time"] for e in ev] == sorted(e["time"] for e in ev)
        order = [run[0]["index"] for run in runs(r)]
        n = len(r["chords"])
        assert order in (list(range(n)), list(range(n)) * 2), order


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


def test_events_do_not_ring_into_the_next_chord():
    for r in ALL_RESULTS:
        rs = runs(r)
        for run, nxt in zip(rs, rs[1:]):
            assert end_of(run) <= nxt[0]["time"] + EPS, "前のコードの音が次のコードに重なっている"
        for e in r["events"]:
            assert e["duration"] > 0 and 0 < e["velocity"] <= 1 and e["midi"]


def test_last_chord_rings_until_the_end():
    for r in ALL_RESULTS:
        last = runs(r)[-1]
        assert last[0]["index"] == len(r["chords"]) - 1
        assert abs(end_of(last) - end_of(r["events"])) <= EPS
        assert all(abs(e["time"] + e["duration"] - end_of(last)) <= EPS for e in last), "最後の和音は全部の音を最後まで伸ばす"


def test_every_song_ends_with_a_rolled_chord():
    for r in ALL_RESULTS:
        last = runs(r)[-1]
        assert all(len(e["midi"]) == 1 for e in last)
        assert [e["midi"][0] for e in last] == sorted(r["notes"][-1]["midi"]), "下から1音ずつ鳴らす"
        times = [e["time"] for e in last]
        assert times == sorted(set(times))


def test_last_two_chords_are_slower_in_events_too():
    for r in ALL_RESULTS:
        rs = runs(r)
        span = [nxt[0]["time"] - run[0]["time"] for run, nxt in zip(rs, rs[1:])]
        assert span[-1] > span[-2] + EPS, "最後から2つ目のコードでテンポが落ちていない"


# ---------- 活動性で弾き方が変わる ----------

def test_calm_person_gets_arpeggio():
    for s in range(10):
        r = build_response(CALM, seed=s)
        for run in runs(r)[:-1]:
            note = r["notes"][run[0]["index"]]
            assert all(len(e["midi"]) == 1 for e in run), "分散和音なのに同時に鳴っている"
            assert len({e["time"] for e in run}) == len(run) == 8, "4拍を8分音符で弾いていない"
            assert run[0]["midi"][0] == note["midi"][0], "最初に低音（根音）を鳴らす"


def test_middle_person_gets_held_chords():
    for s in range(10):
        r = build_response(MIDDLE, seed=s)
        assert [(e["time"], e["duration"], e["midi"]) for run in runs(r)[:-1] for e in run] == \
            [(n["time"], n["duration"], n["midi"]) for n in r["notes"][:-1]]


def test_lively_person_gets_a_beat():
    for s in range(10):
        r = build_response(LIVELY, seed=s)
        for run in runs(r)[:-1]:
            note = r["notes"][run[0]["index"]]
            assert len(run) == 2, "2拍を1拍ずつ刻んでいない"
            assert all(e["midi"] == note["midi"] for e in run), "毎拍コード全体を鳴らす"
            assert run[0]["velocity"] > run[1]["velocity"], "1拍目を強く"


def test_lively_person_plays_the_progression_twice():
    for s in range(10):
        r = build_response(LIVELY, seed=s)
        rs = runs(r)
        n = len(r["chords"])
        assert len(rs) == 2 * n
        # 1回目は同じ速さのまま。最後の主和音も伸ばさずに2回目へつなぐ
        starts = [run[0]["time"] for run in rs[:n + 1]]
        spans = [b - a for a, b in zip(starts, starts[1:])]
        assert max(spans) - min(spans) <= EPS
        assert len(rs[n - 1]) == 2 and rs[n - 1][0]["midi"] == r["notes"][-1]["midi"]
        # 2回目は notes と同じ時間の並びで弾く（notes は終わりの1回分）
        offset = rs[n][0]["time"]
        for k in range(n):
            assert abs(rs[n + k][0]["time"] - offset - r["notes"][k]["time"]) <= EPS


def test_slower_people_play_it_once():
    for a in (CALM, MIDDLE):
        for s in range(5):
            r = build_response(a, seed=s)
            assert len(runs(r)) == len(r["chords"])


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
