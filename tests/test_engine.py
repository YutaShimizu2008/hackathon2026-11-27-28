"""生成エンジンのテスト（要件書 10章の受け入れ条件を中心に）"""
import random
import re

import pytest

from engine import build_response

# 実装とは別に持つコード表（実装の表をそのまま使うと答え合わせにならないため）
QUALITY = {
    "": {0, 4, 7}, "m": {0, 3, 7}, "maj7": {0, 4, 7, 11}, "m7": {0, 3, 7, 10},
    "7": {0, 4, 7, 10}, "maj9": {0, 2, 4, 7, 11}, "m9": {0, 2, 3, 7, 10},
    "9": {0, 2, 4, 7, 10}, "7sus4": {0, 5, 7, 10}, "m6": {0, 3, 7, 9},
    "6": {0, 4, 7, 9}, "69": {0, 2, 4, 7, 9},  # 最後の主和音（主音を一番上に置くため）
}
LETTER = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# 最後は必ず主和音に戻る（偽終止で終わらない）
ALLOWED_ENDINGS = {
    ("D", "T"),     # 全終止（IIm7→V7→I、IV→V7→I。短調は ♭VI→V7→Im、IVm→V7→Im）
    ("bVII", "T"),  # 長調: ♭VI→♭VII→I（同主短調から借用）
    ("Dp", "T"),    # 短調: ♭VI→♭VII→Im
    ("Sm", "T"),    # 長調: IV→IVm→I
    ("S", "T"),     # 短調: IV→IVm→Im
}


def parse_chord(name):
    m = re.fullmatch(r"([A-G])([#b]?)(.*)", name)
    assert m, f"読めないコード名: {name}"
    root = (LETTER[m.group(1)] + {"": 0, "#": 1, "b": -1}[m.group(2)]) % 12
    assert m.group(3) in QUALITY, f"知らない種類: {name}"
    return root, {(root + i) % 12 for i in QUALITY[m.group(3)]}


def random_answers(rng):
    return {f"q{i}": rng.randint(1, 5) for i in range(1, 16)}


def many_results(n=300):
    rng = random.Random(2026)
    for _ in range(n):
        yield build_response(
            random_answers(rng),
            seed=rng.randint(0, 2**31 - 1),
            adjust=rng.choice([None, None, "brighter", "surprising", "calmer"]),
        )


ALL_RESULTS = list(many_results())


def with_traits(**levels):
    """特性ごとに 'high' / 'low' を指定して15問の回答を作る。"""
    groups = {
        "openness": ("q1", "q2", "q3"), "extraversion": ("q4", "q5", "q6"),
        "conscientiousness": ("q7", "q8", "q9"), "agreeableness": ("q10", "q11", "q12"),
        "emotionalStability": ("q13", "q14", "q15"),
    }
    answers = {f"q{i}": 3 for i in range(1, 16)}
    for trait, level in levels.items():
        normal, normal2, reversed_q = groups[trait]
        hi = level == "high"
        answers[normal] = answers[normal2] = 5 if hi else 1
        answers[reversed_q] = 1 if hi else 5
    return answers


# ---------- どんな入力でも壊れない ----------

def test_four_to_eight_chords():
    for r in ALL_RESULTS:
        assert 4 <= len(r["chords"]) <= 8
        assert len(r["chords"]) == len(r["functionalHarmony"]) == len(r["notes"]) == len(r["degrees"])


def test_chord_names_match_the_sound():
    # 受け入れ条件: コード名と実際の音が一致する
    for r in ALL_RESULTS:
        for name, note in zip(r["chords"], r["notes"]):
            root, pcs = parse_chord(name)
            played = {m % 12 for m in note["midi"]}
            assert played == pcs, f"{name} なのに {sorted(played)} が鳴る"
            assert note["midi"][0] % 12 == root, f"{name} の一番下が根音じゃない"


def test_starts_on_tonic_and_ends_with_a_cadence():
    # 受け入れ条件: 進行は調性・機能・終止のルールで検証される
    for r in ALL_RESULTS:
        f = r["functionalHarmony"]
        assert f[0] == "T"
        assert (f[-2], f[-1]) in ALLOWED_ENDINGS, f"終わり方がおかしい: {f}"


def test_no_same_chord_twice_in_a_row():
    for r in ALL_RESULTS:
        for a, b in zip(r["chords"], r["chords"][1:]):
            assert a != b


def test_notes_are_playable():
    for r in ALL_RESULTS:
        t = 0.0
        for note in r["notes"]:
            assert note["time"] == pytest.approx(t, abs=0.002)
            assert note["duration"] > 0
            assert all(28 <= m <= 84 for m in note["midi"])
            t = note["time"] + (note["duration"] if note is not r["notes"][-1] else 0)
        assert 60 <= r["tempo"] <= 130


def test_voice_leading_is_smooth():
    # 上の声部が和音ごとに大きく跳ばない
    for r in ALL_RESULTS:
        uppers = [n["midi"][1:] for n in r["notes"]]
        for prev, cur in zip(uppers, uppers[1:]):
            move = sum(min(abs(c - p) for p in prev) for c in cur)
            assert move <= 8, f"{r['chords']} で動きが大きすぎる: {move}"


def test_features_are_between_zero_and_one():
    for r in ALL_RESULTS:
        for v in list(r["personalityFeatures"].values()) + list(r["musicFeatures"].values()):
            assert 0.0 <= v <= 1.0


def test_explanations_point_at_real_chords():
    for r in ALL_RESULTS:
        assert r["title"] and r["summary"] and r["disclaimer"]
        for e in r["explanation"]:
            assert r["chords"][e["index"]] == e["chord"]
        assert [m["axis"] for m in r["musicReasons"]] == ["arousal", "valence", "depth", "stability", "novelty"]


# ---------- 再現性 ----------

def test_same_input_and_seed_give_same_result():
    a = with_traits(openness="high")
    assert build_response(a, seed=123) == build_response(a, seed=123)
    assert build_response(a, seed=123, adjust="brighter") == build_response(a, seed=123, adjust="brighter")


def test_new_seed_gives_other_patterns():
    # 受け入れ条件: 同じ診断結果から別パターンを生成できる
    a = with_traits(openness="high")
    progressions = {tuple(build_response(a, seed=s)["chords"]) for s in range(20)}
    assert len(progressions) >= 5


def test_no_answers_still_works():
    r = build_response({})
    assert 4 <= len(r["chords"]) <= 8


# ---------- 性格が音に反映される ----------

def test_contrasting_people_sound_different():
    # 受け入れ条件: 対照的な2人の回答から異なる進行が生成される
    quiet = with_traits(extraversion="low", agreeableness="high", openness="high")
    lively = with_traits(extraversion="high", agreeableness="low", emotionalStability="high")
    q, l = build_response(quiet, seed=1), build_response(lively, seed=1)
    assert l["tempo"] - q["tempo"] >= 30
    assert q["mode"] == "minor" and l["mode"] == "major"
    assert q["chords"] != l["chords"]


def test_three_profiles_are_distinguishable():
    # 受け入れ条件: 3種類の回答パターンで聴いて区別できる進行が出る
    profiles = [
        with_traits(extraversion="high", emotionalStability="high"),
        with_traits(extraversion="low", emotionalStability="low", openness="high"),
        with_traits(conscientiousness="high", openness="low"),
    ]
    sounds = {(r["tempo"], r["mode"], tuple(r["chords"])) for r in (build_response(p, seed=7) for p in profiles)}
    assert len(sounds) == 3


def test_stable_person_ends_with_ii_v_i_and_free_person_avoids_the_dominant():
    # 仕様変更: 全員が主和音に戻る。個性は最後の3コードの形で出す
    tidy = with_traits(conscientiousness="high", openness="low")
    free = with_traits(conscientiousness="low", openness="high")
    for s in range(10):
        assert build_response(tidy, seed=s)["degrees"][-3:] == ["IIm", "V", "I"]
        assert build_response(free, seed=s)["degrees"][-3:] == ["♭VI", "♭VII", "I"]


def test_open_person_gets_more_borrowed_chords():
    def borrowed(a):
        return sum(
            sum(f in ("Sm", "bVI", "S+", "bII") for f in build_response(a, seed=s)["functionalHarmony"])
            for s in range(30)
        )
    assert borrowed(with_traits(openness="high", conscientiousness="low")) > \
        borrowed(with_traits(openness="low", conscientiousness="high"))


# ---------- 再生成ボタン ----------

def test_every_button_changes_the_sound():
    # 押しても何も変わらないボタンにしない
    profiles = [
        with_traits(),
        with_traits(extraversion="low", agreeableness="high", emotionalStability="low"),
        with_traits(extraversion="high", emotionalStability="high"),
        with_traits(conscientiousness="high", openness="low"),
        with_traits(openness="high", conscientiousness="low"),
    ]
    for a in profiles:
        for s in range(5):
            base = build_response(a, seed=s)
            for adj in ("brighter", "surprising", "calmer"):
                changed = build_response(a, seed=s, adjust=adj)
                assert (changed["notes"], changed["tempo"]) != (base["notes"], base["tempo"]), \
                    f"{adj} を押しても音が変わらない: {base['chords']}"


def test_brighter_always_gives_major():
    sad = with_traits(extraversion="low", emotionalStability="low")
    for s in range(10):
        assert build_response(sad, seed=s)["mode"] == "minor"
        assert build_response(sad, seed=s, adjust="brighter")["mode"] == "major"


def test_adjust_buttons_move_the_right_axis():
    a = with_traits()
    base = build_response(a, seed=5)
    assert build_response(a, seed=5, adjust="brighter")["musicFeatures"]["valence"] > base["musicFeatures"]["valence"]
    assert build_response(a, seed=5, adjust="surprising")["musicFeatures"]["novelty"] > base["musicFeatures"]["novelty"]
    assert build_response(a, seed=5, adjust="calmer")["tempo"] < base["tempo"]
