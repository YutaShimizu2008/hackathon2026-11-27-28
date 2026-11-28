"""曲として完成した形のテスト

8コード = 前半4コード（問い。主和音から始めてドミナントで止める）
        + 後半4コード（答え。主和音から始め直し、最後の3コードで個性を出して必ず主和音で終わる）
"""
import pytest

from engine import build_response
from test_engine import ALL_RESULTS, LETTER, parse_chord, with_traits

KEY_PC = {"C": 0, "D": 2, "Eb": 3, "E": 4, "F": 5, "G": 7, "A": 9, "Bb": 10, "B": 11}

# 安定性・意外性で最後の3コードが決まる。明るさが低いと短調になる
TIDY = dict(conscientiousness="high", openness="low")          # 安定性 0.95 / 意外性 0.0
MIDDLE = dict()                                                 # 安定性 0.5  / 意外性 0.5
FREE = dict(conscientiousness="low", openness="high")          # 安定性 0.05 / 意外性 1.0
LOOSE = dict(conscientiousness="low", openness="low")          # 安定性 0.25 / 意外性 0.3
DARK = dict(extraversion="low", emotionalStability="low")      # 明るさ 0.1 → 短調

ENDINGS = [
    (TIDY, "major", ["IIm", "V", "I"]),
    (MIDDLE, "major", ["IV", "V", "I"]),
    (FREE, "major", ["♭VI", "♭VII", "I"]),
    (LOOSE, "major", ["IV", "IVm", "I"]),
    (TIDY, "minor", ["♭VI", "V", "Im"]),
    (MIDDLE, "minor", ["IVm", "V", "Im"]),
    (FREE, "minor", ["♭VI", "♭VII", "Im"]),
    (LOOSE, "minor", ["IV", "IVm", "Im"]),
]


def tonic_pc(r):
    return KEY_PC[r["key"]]


# ---------- どんな入力でも ----------

def test_everyone_gets_eight_chords():
    for r in ALL_RESULTS:
        assert len(r["chords"]) == 8


def test_first_half_starts_on_tonic_and_stops_on_the_dominant():
    # 前半は問い: 主和音から始めて、ドミナントで止める（半終止）
    for r in ALL_RESULTS:
        f = r["functionalHarmony"]
        assert f[0] == "T" and f[3] == "D", f


def test_second_half_starts_again_from_the_opening_chord():
    # 後半は前半の出だし（同じ主和音）から始め直す
    for r in ALL_RESULTS:
        assert r["functionalHarmony"][4] == "T"
        assert r["chords"][4] == r["chords"][0]


def test_always_ends_on_the_tonic():
    for r in ALL_RESULTS:
        assert r["functionalHarmony"][-1] == "T"
        root, _ = parse_chord(r["chords"][-1])
        assert root == tonic_pc(r), f"{r['key']} の曲が {r['chords'][-1]} で終わっている"


def test_last_chord_has_the_tonic_on_top():
    for r in ALL_RESULTS:
        assert max(r["notes"][-1]["midi"]) % 12 == tonic_pc(r), \
            f"{r['chords'][-1]} の一番上が主音じゃない: {r['notes'][-1]['midi']}"


def test_cadence_dominant_is_a_seventh_chord():
    # 最後の V は 7th を必ず持つ（V7。sus4 や三和音にしない）
    for r in ALL_RESULTS:
        if r["functionalHarmony"][-2] == "D":
            suffix = r["chords"][-2].lstrip("ABCDEFG#b")
            assert suffix in ("7", "9"), r["chords"]


def test_last_two_chords_slow_down():
    for r in ALL_RESULTS:
        d = [n["duration"] for n in r["notes"]]
        assert all(x == pytest.approx(d[0], abs=0.002) for x in d[:6])
        assert d[6] > d[0], "最後から2つ目でテンポが落ちていない"
        assert d[7] > 2 * d[0], "最後の和音が伸びていない"


# ---------- 最後の3コードで個性を出す ----------

@pytest.mark.parametrize("traits, mode, expected", ENDINGS)
def test_ending_shape_follows_personality(traits, mode, expected):
    answers = with_traits(**traits, **(DARK if mode == "minor" else {}))
    for s in range(8):
        r = build_response(answers, seed=s)
        assert r["mode"] == mode
        assert r["degrees"][-3:] == expected, r["chords"]


def test_stable_major_ending_is_ii7_v7_i():
    for s in range(8):
        chords = build_response(with_traits(**TIDY), seed=s)["chords"]
        assert chords[-3].endswith(("m7", "m9")) and chords[-2].endswith(("7", "9")), chords


def test_surprising_button_gives_the_borrowed_ending():
    for traits in (TIDY, MIDDLE, LOOSE):
        for s in range(5):
            r = build_response(with_traits(**traits), seed=s, adjust="surprising")
            assert r["degrees"][-3:] == ["♭VI", "♭VII", "I"]
