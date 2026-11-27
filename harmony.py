"""中間軸 → T・S・D の骨格 → 具体的なコードと鳴らす音

流れ:
  1. 中間軸から 長調/短調・テンポ・コード数・終止の形 を決める
  2. 中間軸で重みを変えた遷移表（マルコフ連鎖）で骨格の候補をたくさん作る
  3. 候補ごとに「安定感」「意外さ」を測り、目標に一番近いものを選ぶ
  4. 機能 → 度数 → コード名、深さで 7th/9th/sus4 を足す
  5. 前の和音から一番近い形を選んで（声部連結）MIDIノートにする
"""
import random

NOTE_SHARP = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
NOTE_FLAT = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
KEY_PC = {"C": 0, "D": 2, "Eb": 3, "E": 4, "F": 5, "G": 7, "A": 9, "Bb": 10, "B": 11}

MAJOR_KEYS = ["C", "D", "Eb", "F", "G", "A", "Bb"]
MINOR_KEYS = ["A", "D", "E", "C", "G", "B"]
FLAT_KEYS = {("major", "F"), ("major", "Bb"), ("major", "Eb"),
             ("minor", "D"), ("minor", "G"), ("minor", "C")}

# 機能 → (主音からの半音数, 三和音の種類, 度数の表記)
FUNCTIONS = {
    "major": {
        "T":  (0, "maj", "I"),
        "Tp": (9, "min", "VIm"),
        "Dp": (4, "min", "IIIm"),
        "S":  (5, "maj", "IV"),
        "Sp": (2, "min", "IIm"),
        "D":  (7, "dom", "V"),
        "B1": (5, "min", "IVm"),   # 同主短調から借用
        "B2": (8, "maj", "♭VI"),   # 同主短調から借用
    },
    "minor": {
        "T":  (0, "min", "Im"),
        "Tp": (3, "maj", "♭III"),
        "Dp": (10, "maj", "♭VII"),
        "S":  (5, "min", "IVm"),
        "Sp": (8, "maj", "♭VI"),
        "D":  (7, "dom", "V"),      # 和声的短音階のV
        "B1": (5, "maj", "IV"),     # 同主長調から借用
        "B2": (1, "maj", "♭II"),    # ナポリの和音
    },
}

# 画面に出す機能名（借用和音は調によって名前が変わる）
DISPLAY_LABEL = {
    "major": {"B1": "Sm", "B2": "bVI"},
    "minor": {"B1": "S+", "B2": "bII"},
}

BORROWED = ("B1", "B2")

# 基本の遷移の重み（同じ機能が続く遷移は持たない）
BASE_TRANSITIONS = {
    "T":  {"Tp": 0.25, "S": 0.30, "Sp": 0.20, "D": 0.25},
    "Tp": {"S": 0.35, "Sp": 0.35, "D": 0.20, "T": 0.10},
    "Dp": {"Tp": 0.35, "S": 0.35, "Sp": 0.15, "T": 0.15},
    "S":  {"D": 0.45, "T": 0.25, "Sp": 0.15, "Tp": 0.15},
    "Sp": {"D": 0.75, "S": 0.15, "Tp": 0.10},
    "D":  {"T": 0.70, "Tp": 0.30},
    "B1": {"D": 0.55, "T": 0.45},
    "B2": {"D": 0.55, "T": 0.25, "B1": 0.20},
}

# コードの種類 → 根音からの半音
INTERVALS = {
    "": [0, 4, 7],
    "m": [0, 3, 7],
    "maj7": [0, 4, 7, 11],
    "m7": [0, 3, 7, 10],
    "7": [0, 4, 7, 10],
    "maj9": [0, 4, 7, 11, 14],
    "m9": [0, 3, 7, 10, 14],
    "9": [0, 4, 7, 10, 14],
    "7sus4": [0, 5, 7, 10],
    "m6": [0, 3, 7, 9],
}

N_CANDIDATES = 40


# ---------- 1. 全体のパラメータ ----------

def choose_mode(valence: float) -> str:
    return "minor" if valence < 0.45 else "major"


def choose_tempo(arousal: float) -> int:
    return int(round(60 + arousal * 70))  # 60〜130 BPM


def choose_shape(arousal: float, novelty: float) -> tuple[int, int]:
    """(コード数, 1コードの拍数)。活動的なほどコードの切り替えが速い。"""
    beats = 2 if arousal >= 0.7 else 4
    if beats == 2:
        return 8, beats
    if novelty >= 0.55 or arousal >= 0.6:
        return 6, beats
    return 4, beats


def deceptive_target(mode: str) -> str:
    # 偽終止の行き先: 長調は VIm（Tp）、短調は ♭VI（Sp）
    return "Tp" if mode == "major" else "Sp"


def choose_cadence(stability: float, novelty: float, mode: str, rng: random.Random) -> tuple[str, str]:
    """最後の2つ。安定性が高いほど主和音にしっかり戻る。"""
    deceptive = ("D", deceptive_target(mode))
    if stability >= 0.6:
        return ("D", "T")                       # 全終止
    if stability < 0.35:
        return deceptive                        # 偽終止（言い切らない）
    options = [("D", "T"), ("S", "T"), ("B1", "T"), deceptive]
    weights = [0.5, 0.3, 0.1 + 0.5 * novelty, 0.15]
    return rng.choices(options, weights=weights)[0]


# ---------- 2. 骨格の候補を作る ----------

def build_transitions(stability: float, novelty: float, mode: str) -> dict[str, dict[str, float]]:
    table = {src: dict(dst) for src, dst in BASE_TRANSITIONS.items()}
    if mode == "minor":
        # 短調の偽終止は V → ♭VI
        table["D"] = {"T": table["D"]["T"], "Sp": table["D"].pop("Tp")}
    deceptive = deceptive_target(mode)

    # 意外性: 寄り道（Dp）と借用和音へ進みやすくする
    b1 = max(0.0, novelty - 0.3) * 0.8
    b2 = max(0.0, novelty - 0.5) * 0.8
    table["T"]["Dp"] = 0.25 * novelty
    for src, scale in (("T", 1.0), ("Tp", 0.7), ("S", 1.0)):
        table[src]["B1"] = b1 * scale
        table[src]["B2"] = b2 * scale

    # 安定性: 主和音へ戻る遷移を強め、偽終止（D→Tp）を弱める
    for dst in table.values():
        if "T" in dst:
            dst["T"] *= 0.4 + 1.2 * stability
    table["D"][deceptive] *= (1.5 - stability) * (0.5 + novelty)
    return table


def _walk(length: int, cadence: tuple[str, str], table, rng: random.Random):
    funcs = ["T"]
    while len(funcs) < length - 2:
        options = table[funcs[-1]]
        nxt = rng.choices(list(options), weights=list(options.values()))[0]
        funcs.append(nxt)
    # 終止の直前とつながるか
    if table[funcs[-1]].get(cadence[0], 0) <= 0:
        return None
    return funcs + list(cadence)


def measure(funcs: list[str]) -> tuple[float, float]:
    """(主和音の割合, 意外さ)。候補を比べるための物差し。"""
    n = len(funcs)
    tonic = funcs.count("T") / n
    borrowed = sum(f in BORROWED for f in funcs)
    detour = funcs.count("Dp")
    deceptive = sum(1 for a, b in zip(funcs, funcs[1:]) if a == "D" and b != "T")
    surprise = min(1.0, 0.35 * borrowed + 0.15 * detour + 0.2 * deceptive)
    return tonic, surprise


def ping_pong(funcs: list[str]) -> int:
    """A→B→A→B のような行ったり来たりの回数。多いと単調に聞こえる。"""
    return sum(1 for i in range(3, len(funcs))
               if funcs[i] == funcs[i - 2] and funcs[i - 1] == funcs[i - 3])


def choose_skeleton(axes: dict[str, float], length: int, cadence, mode: str,
                    rng: random.Random, avoid: list[str] | None = None) -> list[str]:
    """候補を作って目標に一番近いものを選ぶ。avoid と同じ骨格は選ばない（再生成ボタン用）。"""
    table = build_transitions(axes["stability"], axes["novelty"], mode)
    target_tonic = 0.2 + 0.25 * axes["stability"]
    target_surprise = 0.9 * axes["novelty"]

    best, best_score = None, None
    made = 0
    for _ in range(N_CANDIDATES * 20):
        cand = _walk(length, cadence, table, rng)
        if cand is None or cand == avoid:
            continue
        tonic, surprise = measure(cand)
        score = (abs(tonic - target_tonic) + abs(surprise - target_surprise)
                 + 0.15 * ping_pong(cand) + rng.random() * 0.03)
        if best_score is None or score < best_score:
            best, best_score = cand, score
        made += 1
        if made >= N_CANDIDATES:
            break
    if best is None:  # 念のため。ここに来ることはほぼない
        best = ["T", "S"] + ["T", "S"] * ((length - 4) // 2) + list(cadence)
    return best


# ---------- 4. コード名 ----------

def chord_suffix(func: str, triad: str, axes: dict[str, float], mode: str, is_last: bool) -> str:
    depth, stability = axes["depth"], axes["stability"]
    if triad == "dom":
        if depth < 0.3:
            return ""
        if depth >= 0.5 and stability < 0.4:
            return "7sus4"
        if depth >= 0.7 and mode == "major":
            return "9"
        return "7"
    if mode == "major" and func == "B1" and depth >= 0.35:
        return "m6"
    # 短調の IV（借用）と ♭VII は maj7 にすると調の外の音が入るので 7 にする
    if mode == "minor" and func in ("B1", "Dp") and depth >= 0.35:
        return "7"
    if depth < 0.35:
        return "" if triad == "maj" else "m"
    if (depth >= 0.65 and func in ("T", "Tp", "S", "Sp")) or (is_last and func == "T" and depth >= 0.5):
        return "maj9" if triad == "maj" else "m9"
    return "maj7" if triad == "maj" else "m7"


def note_name(pc: int, mode: str, key: str, func: str) -> str:
    use_flat = (mode, key) in FLAT_KEYS or (mode, func) in {("major", "B2"), ("minor", "B2")}
    return (NOTE_FLAT if use_flat else NOTE_SHARP)[pc % 12]


# ---------- 5. ボイシング ----------

def _upper_candidates(pcs: list[int]) -> list[list[int]]:
    out = []
    for rot in range(len(pcs)):
        order = pcs[rot:] + pcs[:rot]
        for start in range(50, 66):
            if start % 12 != order[0]:
                continue
            notes = [start]
            for pc in order[1:]:
                n = notes[-1] + 1
                while n % 12 != pc:
                    n += 1
                notes.append(n)
            if notes[-1] <= 79:
                out.append(notes)
    return out


def voice(root_pc: int, suffix: str, prev_upper: list[int] | None, center_target: float = 62) -> list[int]:
    """低音に根音、上に残りの音。前の和音から一番動きが少ない形を選ぶ。
    center_target: 上の声部の中心の高さ（明るいほど高い音域で鳴らす）
    """
    intervals = INTERVALS[suffix]
    pcs = [(root_pc + i) % 12 for i in intervals]
    upper_pcs = pcs if len(pcs) == 3 else pcs[1:]
    bass = 36 + root_pc

    def cost(notes):
        center = abs(sum(notes) / len(notes) - center_target)
        if prev_upper is None:
            return center
        move = sum(min(abs(n - p) for p in prev_upper) for n in notes)
        return move + 0.3 * center

    upper = min(_upper_candidates(upper_pcs), key=cost)
    return [bass] + upper


# ---------- まとめ ----------

def generate(axes: dict[str, float], rng: random.Random, avoid: list[str] | None = None) -> dict:
    mode = choose_mode(axes["valence"])
    key = rng.choice(MAJOR_KEYS if mode == "major" else MINOR_KEYS)
    key_pc = KEY_PC[key]
    tempo = choose_tempo(axes["arousal"])
    length, beats = choose_shape(axes["arousal"], axes["novelty"])
    cadence = choose_cadence(axes["stability"], axes["novelty"], mode, rng)
    skeleton = choose_skeleton(axes, length, cadence, mode, rng, avoid)

    sec_per_chord = beats * 60 / tempo
    center_target = 62 + (axes["valence"] - 0.5) * 10  # 明るいほど高い音域
    chords, labels, degrees, suffixes, notes = [], [], [], [], []
    prev_upper = None
    for i, func in enumerate(skeleton):
        offset, triad, degree = FUNCTIONS[mode][func]
        is_last = i == len(skeleton) - 1
        suffix = chord_suffix(func, triad, axes, mode, is_last)
        root_pc = (key_pc + offset) % 12
        midi = voice(root_pc, suffix, prev_upper, center_target)
        prev_upper = midi[1:]

        chords.append(note_name(root_pc, mode, key, func) + suffix)
        labels.append(DISPLAY_LABEL[mode].get(func, func))
        degrees.append(degree)
        suffixes.append(suffix)
        duration = sec_per_chord * (2 if is_last else 1)  # 最後の和音は長めに伸ばす
        notes.append({"time": round(i * sec_per_chord, 3), "duration": round(duration, 3), "midi": midi})

    return {
        "key": key,
        "mode": mode,
        "tempo": tempo,
        "beatsPerChord": beats,
        "skeleton": skeleton,          # 内部用（B1/B2のまま）
        "functionalHarmony": labels,
        "degrees": degrees,
        "chords": chords,
        "suffixes": suffixes,
        "notes": notes,
        "cadence": cadence,
    }
