"""中間軸 → T・S・D の骨格 → 具体的なコードと鳴らす音

曲の形（全員8コード）:
  前半4コード（問い）  T → ? → ? → D          主和音から始めて、ドミナントで止める（半終止）
  後半4コード（答え）  T → 終わり方の2つ → T    前半と同じ主和音から始め直し、必ず主和音で終わる

流れ:
  1. 中間軸から 長調/短調・テンポ・1コードの拍数・終わり方 を決める
  2. 中間軸で重みを変えた遷移表（マルコフ連鎖）で前半の候補をたくさん作る
  3. 候補ごとに「安定感」「意外さ」を測り、目標に一番近いものを選ぶ
  4. 機能 → 度数 → コード名、深さで 7th/9th/sus4 を足す
  5. 曲全体で動きが一番少なくなる形の並びを選んで（声部連結）MIDIノートにする。最後の和音は一番上を主音にする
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
        "B3": (10, "maj", "♭VII"),  # 同主短調から借用（終わり方 ♭VI→♭VII→I で使う）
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
    "major": {"B1": "Sm", "B2": "bVI", "B3": "bVII"},
    "minor": {"B1": "S+", "B2": "bII"},
}

BORROWED = ("B1", "B2", "B3")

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

# 終わり方: 最後の主和音の前の2つ（最後の3コード = この2つ + T）
#   stable   安定性が高い            長調 IIm7→V7→I    短調 ♭VI→V7→Im
#   middle   真ん中                  長調 IV→V7→I      短調 IVm→V7→Im
#   borrowed 意外性が高い            長調 ♭VI→♭VII→I   短調 ♭VI→♭VII→Im（ドミナントを通らない）
#   plagal   安定性も意外性も低い     長調 IV→IVm→I     短調 IV→IVm→Im
ENDINGS = {
    "major": {"stable": ("Sp", "D"), "middle": ("S", "D"), "borrowed": ("B2", "B3"), "plagal": ("S", "B1")},
    "minor": {"stable": ("Sp", "D"), "middle": ("S", "D"), "borrowed": ("Sp", "Dp"), "plagal": ("B1", "S")},
}
NOVELTY_HIGH = 0.6     # 「もっと意外に」は意外性を 0.65 以上にするので、押すと借用の終わり方になる
STABILITY_HIGH = 0.6
LOW = 0.4

N_CHORDS = 8
RITARDANDO = (1.1, 1.25)   # 最後から2つ目・最後のコードを、この倍率でゆっくりにする
FINAL_HOLD = 2             # 最後の和音は、さらに2つ分の長さ伸ばす
MAX_MOVE = 8               # 上の声部がこれより大きく動く形は、ほかに選べるなら選ばない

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
    "6": [0, 4, 7, 9],
    "69": [0, 4, 7, 9, 14],
}

N_CANDIDATES = 40


# ---------- 1. 全体のパラメータ ----------

def choose_mode(valence: float) -> str:
    return "minor" if valence < 0.45 else "major"


def choose_tempo(arousal: float) -> int:
    return int(round(60 + arousal * 70))  # 60〜130 BPM


def choose_beats(arousal: float) -> int:
    """1コードの拍数。活動的なほどコードの切り替えが速い。"""
    return 2 if arousal >= 0.7 else 4


def choose_ending(stability: float, novelty: float) -> str:
    """最後の3コードの形。意外性を先に見るのは、「もっと意外に」を押したら終わり方まで変わるようにするため。"""
    if novelty >= NOVELTY_HIGH:
        return "borrowed"
    if stability >= STABILITY_HIGH:
        return "stable"
    if stability < LOW and novelty < LOW:
        return "plagal"
    return "middle"


def deceptive_target(mode: str) -> str:
    # 偽終止の行き先: 長調は VIm（Tp）、短調は ♭VI（Sp）。前半の途中でだけ使う
    return "Tp" if mode == "major" else "Sp"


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


def _walk_question(table, rng: random.Random):
    """前半（T ? ? D）。真ん中の2つを遷移表で選び、最後の D へつながるものだけ使う。"""
    funcs = ["T"]
    for _ in range(2):
        options = table[funcs[-1]]
        funcs.append(rng.choices(list(options), weights=list(options.values()))[0])
    if table[funcs[-1]].get("D", 0) <= 0:
        return None
    return funcs + ["D"]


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


def choose_skeleton(axes: dict[str, float], ending: tuple[str, str], mode: str,
                    rng: random.Random, avoid: list[str] | None = None) -> list[str]:
    """前半の候補を作って目標に一番近いものを選び、後半（T + 終わり方 + T）とつなげる。
    avoid と同じ骨格は選ばない（再生成ボタン用）。"""
    table = build_transitions(axes["stability"], axes["novelty"], mode)
    answer = ["T", *ending, "T"]
    target_tonic = 0.35 + 0.15 * axes["stability"]   # 主和音は最低でも 8つ中3つ（0.375）
    target_surprise = 0.9 * axes["novelty"]

    best, best_score = None, None
    made = 0
    for _ in range(N_CANDIDATES * 20):
        question = _walk_question(table, rng)
        if question is None:
            continue
        cand = question + answer
        if cand == avoid:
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
        best = ["T", "S", "Sp", "D"] + answer
    return best


# ---------- 4. コード名 ----------

def chord_suffix(func: str, triad: str, axes: dict[str, float], mode: str, role: str = "") -> str:
    """role: "cadence" = 終わり方の2つ、"final" = 最後の主和音、"" = それ以外"""
    depth, stability = axes["depth"], axes["stability"]
    if role == "final":
        # 一番上に主音を置くので、主音の半音下の音（長7度）とぶつかる maj7 / maj9 は使わず、6 / 6/9 にする
        if depth < 0.35:
            return "" if triad == "maj" else "m"
        if depth < 0.65:
            return "6" if triad == "maj" else "m7"
        return "69" if triad == "maj" else "m9"
    if triad == "dom":
        if role == "cadence":
            # 終わりの V は必ず V7。sus4 や三和音にすると、主和音へ帰る力が弱くなる
            return "9" if depth >= 0.7 and mode == "major" else "7"
        if depth < 0.3:
            return ""
        if depth >= 0.5 and stability < 0.4:
            return "7sus4"   # 前半の終わり（半終止）なら、答えを待つ響きになる
        if depth >= 0.7 and mode == "major":
            return "9"
        return "7"
    if role == "cadence" and mode == "major" and func == "Sp":
        return "m9" if depth >= 0.65 else "m7"   # IIm7→V7→I の IIm7
    if mode == "major" and func == "B1" and depth >= 0.35:
        return "m6"
    # 短調の IV（借用）と ♭VII、長調の ♭VII（借用）は maj7 にすると調の外の音が入るので 7 にする
    if (mode, func) in (("minor", "B1"), ("minor", "Dp"), ("major", "B3")) and depth >= 0.35:
        return "7"
    if depth < 0.35:
        return "" if triad == "maj" else "m"
    if depth >= 0.65 and func in ("T", "Tp", "S", "Sp"):
        return "maj9" if triad == "maj" else "m9"
    return "maj7" if triad == "maj" else "m7"


def note_name(pc: int, mode: str, key: str, func: str) -> str:
    use_flat = (mode, key) in FLAT_KEYS or (mode, func) in {("major", "B2"), ("major", "B3"), ("minor", "B2")}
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


def upper_options(root_pc: int, suffix: str, top_pc: int | None = None) -> list[list[int]]:
    """上の声部の形の候補。top_pc を指定すると、一番上がその音の形だけにする。"""
    pcs = [(root_pc + i) % 12 for i in INTERVALS[suffix]]
    if top_pc is None:
        upper_pcs = pcs if len(pcs) == 3 else pcs[1:]   # 4音以上なら根音は低音に任せる
    else:
        # 主音（根音）を一番上に置くので、上にも入れる。
        # 音の高さ順に並べ直しておくと、1オクターブの中に詰めた形（例: C6/9 → D E G A C）が候補に入る
        upper_pcs = sorted(pcs, key=lambda pc: (pc - root_pc) % 12)
    cands = _upper_candidates(upper_pcs)
    if top_pc is not None:
        cands = [c for c in cands if c[-1] % 12 == top_pc] or cands
    return cands


def _move(prev: list[int], cur: list[int]) -> int:
    return sum(min(abs(c - p) for p in prev) for c in cur)


def voice_progression(chords: list[tuple[int, str]], center_target: float, final_top_pc: int) -> list[list[int]]:
    """全部の和音の上の声部をまとめて決める（動的計画法）。
    1つずつ順に決めると、最後の和音（一番上を主音に固定）の直前で大きく跳ぶことがあるので、
    曲全体で「前の和音からの動き + 中心の高さからのずれ」が一番小さくなる並びを選ぶ。
    center_target: 上の声部の中心の高さ（明るいほど高い音域で鳴らす）
    """
    def center(notes):
        return abs(sum(notes) / len(notes) - center_target)

    def step(prev, cur):
        move = _move(prev, cur)
        return move + 0.3 * center(cur) + (100 if move > MAX_MOVE else 0)

    last = len(chords) - 1
    options = [upper_options(r, s, final_top_pc if i == last else None) for i, (r, s) in enumerate(chords)]
    best = [(center(c), [c]) for c in options[0]]
    for cands in options[1:]:
        best = [min(((cost + step(path[-1], c), path + [c]) for cost, path in best), key=lambda x: x[0])
                for c in cands]
    return min(best, key=lambda x: x[0])[1]


# ---------- まとめ ----------

def generate(axes: dict[str, float], rng: random.Random, avoid: list[str] | None = None) -> dict:
    mode = choose_mode(axes["valence"])
    key = rng.choice(MAJOR_KEYS if mode == "major" else MINOR_KEYS)
    key_pc = KEY_PC[key]
    tempo = choose_tempo(axes["arousal"])
    beats = choose_beats(axes["arousal"])
    ending = choose_ending(axes["stability"], axes["novelty"])
    skeleton = choose_skeleton(axes, ENDINGS[mode][ending], mode, rng, avoid)

    roles = [""] * 5 + ["cadence", "cadence", "final"]
    chords, labels, degrees, suffixes, roots = [], [], [], [], []
    for func, role in zip(skeleton, roles):
        offset, triad, degree = FUNCTIONS[mode][func]
        suffix = chord_suffix(func, triad, axes, mode, role)
        root_pc = (key_pc + offset) % 12
        chords.append(note_name(root_pc, mode, key, func) + suffix)
        labels.append(DISPLAY_LABEL[mode].get(func, func))
        degrees.append(degree)
        suffixes.append(suffix)
        roots.append(root_pc)

    center_target = 62 + (axes["valence"] - 0.5) * 10  # 明るいほど高い音域
    uppers = voice_progression(list(zip(roots, suffixes)), center_target, key_pc)

    # 最後の2コードで少しゆっくりにして、最後の和音は長く伸ばす
    sec_per_chord = beats * 60 / tempo
    durations = [sec_per_chord] * (N_CHORDS - 2) + [sec_per_chord * RITARDANDO[0],
                                                     sec_per_chord * RITARDANDO[1] * FINAL_HOLD]
    notes, t = [], 0.0
    for root_pc, upper, duration in zip(roots, uppers, durations):
        notes.append({"time": round(t, 3), "duration": round(duration, 3), "midi": [36 + root_pc] + upper})
        t += duration

    return {
        "key": key,
        "mode": mode,
        "tempo": tempo,
        "beatsPerChord": beats,
        "ending": ending,
        "skeleton": skeleton,          # 内部用（B1/B2/B3のまま）
        "functionalHarmony": labels,
        "degrees": degrees,
        "chords": chords,
        "suffixes": suffixes,
        "notes": notes,
    }
