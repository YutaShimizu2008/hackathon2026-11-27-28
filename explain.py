"""生成結果の説明（タイトル・要約・コードごとの理由・性格→音楽の内訳）

AIに文章を作らせず、生成に使った値からテンプレートで組み立てる。
表示されるコード名や数値は、すべて実際の生成結果から来ている。
"""

TRAIT_LABELS = {
    "openness": "開放性",
    "extraversion": "外向性",
    "conscientiousness": "誠実性",
    "agreeableness": "協調性",
    "emotionalStability": "気持ちの安定",
}

# musicReasons の contributions に足す、文章から来た行（trait の欄に入れる）
TEXT_LABELS = {
    "freeText": "自由記述",
    "instruction": "あなたの一言",
}

AXIS_LABELS = {
    "arousal": "活動性",
    "valence": "明るさ",
    "depth": "深さ",
    "stability": "安定性",
    "novelty": "意外性",
}

# 軸が高い / 低いときの言葉
TITLE_NOUN = {
    "arousal": ("ダンサー", "散歩人"),
    "valence": ("楽天家", "夢想家"),
    "depth": ("詩人", "語り手"),
    "stability": ("灯台守", "旅人"),
    "novelty": ("冒険家", "職人"),
}
TITLE_ADJ = {
    "arousal": ("にぎやかな", "静かな"),
    "valence": ("晴れやかな", "しっとりした"),
    "depth": ("奥深い", "まっすぐな"),
    "stability": ("揺るがない", "自由な"),
    "novelty": ("型破りな", "素朴な"),
}

DISCLAIMER = "性格を正確に診断するものではありません。あなたの回答から着想した音です。"


def make_title(axes: dict[str, float]) -> str:
    ranked = sorted(axes, key=lambda a: abs(axes[a] - 0.5), reverse=True)
    first, second = ranked[0], ranked[1]
    if abs(axes[first] - 0.5) < 0.08:
        return "まんなかの旅人"
    noun = TITLE_NOUN[first][0 if axes[first] >= 0.5 else 1]
    adj = TITLE_ADJ[second][0 if axes[second] >= 0.5 else 1]
    return adj + noun


def _ending(prog: dict) -> str:
    last2 = prog["skeleton"][-2:]
    if last2[1] != "T":
        return "答えを言い切らないまま終わります"
    if last2[0] == "D":
        return "安心できる場所へしっかり戻ります"
    return "やわらかく着地します"


def make_summary(prog: dict, axes: dict[str, float]) -> str:
    pace = "軽やかなテンポで" if axes["arousal"] >= 0.6 else ("ゆったりと" if axes["arousal"] < 0.4 else "")
    start = "落ち着いた場所から始まり"
    skeleton = prog["skeleton"]
    borrowed = sum(f in ("B1", "B2") for f in skeleton)
    if borrowed:
        shade = "思いがけない光が差して" if prog["mode"] == "minor" else "予想外の陰りを通って"
        middle = ("一度だけ" if borrowed == 1 else "何度か") + shade
    elif len(skeleton) >= 6:
        middle = "いくつもの景色を巡って"
    else:
        middle = "まっすぐ進んで"
    parts = [p for p in (pace + start, middle, _ending(prog)) if p]
    return "、".join(parts) + "。"


def chord_reasons(prog: dict, axes: dict[str, float]) -> list[dict]:
    skeleton, chords, suffixes = prog["skeleton"], prog["chords"], prog["suffixes"]
    degrees, mode = prog["degrees"], prog["mode"]
    reasons = []

    def add(i, text):
        reasons.append({"index": i, "chord": chords[i], "degree": degrees[i], "reason": text})

    first = "帰る場所になる主和音から始めます"
    if suffixes[0] in ("maj9", "m9"):
        first += "。深さが高いので9thまで重ねています"
    elif suffixes[0] in ("maj7", "m7"):
        first += "。7thを足して柔らかくしています"
    add(0, first)

    for i in range(1, len(skeleton)):
        f, prev = skeleton[i], skeleton[i - 1]
        is_last = i == len(skeleton) - 1
        if f == "B1":
            text = ("意外性が高いので、同主長調から借りたIVで光を差し込みました" if mode == "minor"
                    else "意外性が高いので、同主短調から借りたIVmで一瞬だけ陰りを入れました")
            add(i, text)
        elif f == "B2":
            text = ("意外性が高いので、ナポリの和音（♭II）でドラマチックに揺らしました" if mode == "minor"
                    else "意外性が高いので、同主短調から借りた♭VIで景色をがらっと変えました")
            add(i, text)
        elif f == "Dp":
            add(i, "少しだけ寄り道する和音です")
        elif suffixes[i] == "7sus4":
            add(i, "安定性が低めなので、解決しきらないsus4の響きにしました")
        elif prev == "D" and f != "T":
            if is_last:
                add(i, "主和音に戻ると見せかけて別の和音で終わる「偽終止」。安定性が低めなので言い切らない終わり方にしました")
            else:
                add(i, "主和音に戻ると見せかけて別の和音へ進む「偽終止」です")
        elif is_last and f == "T":
            if prev == "D":
                add(i, "ドミナントの緊張から主和音へ戻る「全終止」。安心して終わります")
            else:
                add(i, "サブドミナントから主和音へやわらかく戻る「変終止」です")
    return reasons


def _effect(axis: str, prog: dict, axes: dict[str, float]) -> str:
    if axis == "arousal":
        return f"テンポ{prog['tempo']}BPM、コードは{prog['beatsPerChord']}拍ごとに切り替え"
    if axis == "valence":
        return "長調（明るい響き）" if prog["mode"] == "major" else "短調（しっとりした響き）"
    if axis == "depth":
        suffixes = prog["suffixes"]
        if any(s in ("maj9", "m9", "9") for s in suffixes):
            return "9thまで重ねた奥行きのある響き"
        if any(s in ("maj7", "m7", "7", "m6", "7sus4") for s in suffixes):
            return "7thを重ねた柔らかい響き"
        return "三和音中心のシンプルな響き"
    if axis == "stability":
        return _ending(prog)
    borrowed = sum(f in ("B1", "B2") for f in prog["skeleton"])
    return f"調の外から借りた和音を{borrowed}つ" if borrowed else "調の中の和音だけで素直に進む"


def music_reasons(prog: dict, axes: dict[str, float], contributions: dict, adjust_delta: dict,
                  text_delta: dict | None = None) -> list[dict]:
    """text_delta: {"freeText" / "instruction": {軸: 実際に動いた量}}。動かした軸にだけ行を足す。"""
    text_delta = text_delta or {}
    out = []
    for axis, label in AXIS_LABELS.items():
        parts = sorted(contributions[axis].items(), key=lambda kv: abs(kv[1]), reverse=True)
        rows = [{"trait": t, "label": TRAIT_LABELS[t], "delta": round(d, 3) + 0.0} for t, d in parts]
        for part, part_label in TEXT_LABELS.items():
            d = text_delta.get(part, {}).get(axis, 0.0)
            if round(d, 3) != 0:
                rows.append({"trait": part, "label": part_label, "delta": round(d, 3) + 0.0})
        out.append({
            "axis": axis,
            "label": label,
            "value": round(axes[axis], 3),
            "effect": _effect(axis, prog, axes),
            "contributions": rows,
            "adjust": round(adjust_delta.get(axis, 0.0), 3) + 0.0,
        })
    return out
