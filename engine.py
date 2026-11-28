"""回答から結果のJSONまでを組み立てる"""
import random
import time
from typing import Optional

import ai
import arrange
import explain
import harmony
from personality import answers_to_traits, axis_contributions, traits_to_axes

def apply_adjust(axes: dict[str, float], adjust: Optional[str]) -> tuple[dict[str, float], dict[str, float]]:
    """再生成ボタン。押したら必ず聴いてわかる変化が出るように、動かした後の下限/上限も決めている。"""
    out = dict(axes)
    if adjust == "brighter":
        out["valence"] = min(1.0, max(out["valence"] + 0.25, 0.55))   # 必ず長調になる
        out["arousal"] = min(1.0, out["arousal"] + 0.1)               # もともと明るい人でも変化が出るように
    elif adjust == "surprising":
        out["novelty"] = min(1.0, max(out["novelty"] + 0.3, 0.65))    # 借用和音が入りやすくなる
    elif adjust == "calmer":
        out["arousal"] = max(0.0, min(out["arousal"] - 0.25, 0.4))   # ゆったり・4拍ごと
        out["stability"] = min(1.0, out["stability"] + 0.1)
    return out, {a: out[a] - axes[a] for a in out if out[a] != axes[a]}


TEXT_PARTS = ("freeText", "instruction")


def add_deltas(axes: dict[str, float], deltas: dict[str, float]) -> tuple[dict[str, float], dict[str, float]]:
    """AIの数字を足して0〜1に収める。返す差分は、収めた後に実際に動いた量。"""
    out = {a: min(1.0, max(0.0, v + deltas.get(a, 0.0))) for a, v in axes.items()}
    return out, {a: out[a] - axes[a] for a in out if out[a] != axes[a]}


def interpret_texts(texts: dict[str, Optional[str]], given: dict) -> dict[str, Optional[ai.Interpretation]]:
    """自由記述と一言をそれぞれ解釈する。数字を受け取った部分はAIを呼ばずにそれを使う（共有URLの再現用）。
    AIを呼ぶのが2回になっても、待つのは合わせて ai.TIMEOUT_SEC まで。"""
    deadline = time.monotonic() + ai.TIMEOUT_SEC
    out = {}
    for part in TEXT_PARTS:
        if given.get(part) is not None:
            out[part] = ai.validate(given[part])
        else:
            out[part] = ai.interpret(texts[part], part, timeout=deadline - time.monotonic())
    return out


def build_response(answers: dict[str, int], free_text: Optional[str] = None,
                   seed: Optional[int] = None, adjust: Optional[str] = None,
                   instruction: Optional[str] = None, ai_given: Optional[dict] = None) -> dict:
    if seed is None:
        seed = random.SystemRandom().randint(0, 2**31 - 1)

    traits = answers_to_traits(answers)
    # 軸に足す順番: ルール → 自由記述 → 一言 → 再生成ボタン
    # ボタンを最後にするのは、「もっと明るく → 必ず長調」などの保証を一言と組み合わせても崩さないため
    base_axes = traits_to_axes(traits)
    interps = interpret_texts({"freeText": free_text, "instruction": instruction}, ai_given or {})
    text_delta = {}
    for part in TEXT_PARTS:
        if interps[part] is not None:
            base_axes, text_delta[part] = add_deltas(base_axes, interps[part].deltas)
    # ここまでの base_axes が「ボタンを押す前」の軸（文章がなければ、ルールだけの軸と同じ）
    axes, adjust_delta = apply_adjust(base_axes, adjust)
    prog = harmony.generate(axes, random.Random(seed))

    if adjust:
        # ボタンを押す前（同じseed・同じ文章で、ボタンなし）と同じ音なら、別の骨格を選び直す。
        # 「もっと意外に」は、押す前と違う進行になるのが自然なので常に選び直す。
        before = harmony.generate(base_axes, random.Random(seed))
        same_sound = (prog["notes"], prog["tempo"]) == (before["notes"], before["tempo"])
        if adjust == "surprising" or same_sound:
            prog = harmony.generate(axes, random.Random(seed), avoid=before["skeleton"])

    return {
        "title": explain.make_title(axes),
        "summary": explain.make_summary(prog, axes),
        "personalityFeatures": {t: round(v, 3) for t, v in traits.items()},
        "musicFeatures": {a: round(v, 3) for a, v in axes.items()},
        "key": prog["key"],
        "mode": prog["mode"],
        "tempo": prog["tempo"],
        "functionalHarmony": prog["functionalHarmony"],
        "degrees": prog["degrees"],
        "chords": prog["chords"],
        "notes": prog["notes"],
        "events": arrange.make_events(prog["notes"], prog["tempo"], prog["beatsPerChord"], axes["arousal"]),
        "explanation": explain.chord_reasons(prog, axes),
        "musicReasons": explain.music_reasons(prog, axes, axis_contributions(traits), adjust_delta, text_delta),
        "disclaimer": explain.DISCLAIMER,
        "usedAI": any(v is not None for v in interps.values()),
        "ai": {part: (v.to_json() if v is not None else None) for part, v in interps.items()},
        "adjust": adjust,
        "seed": seed,
    }
