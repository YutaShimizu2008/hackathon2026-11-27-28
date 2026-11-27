"""回答から結果のJSONまでを組み立てる"""
import random
from typing import Optional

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


def build_response(answers: dict[str, int], free_text: Optional[str] = None,
                   seed: Optional[int] = None, adjust: Optional[str] = None) -> dict:
    if seed is None:
        seed = random.SystemRandom().randint(0, 2**31 - 1)

    traits = answers_to_traits(answers)
    base_axes = traits_to_axes(traits)
    axes, adjust_delta = apply_adjust(base_axes, adjust)
    prog = harmony.generate(axes, random.Random(seed))

    if adjust:
        # ボタンを押す前（同じseed・調整なし）と同じ音なら、別の骨格を選び直す。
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
        "explanation": explain.chord_reasons(prog, axes),
        "musicReasons": explain.music_reasons(prog, axes, axis_contributions(traits), adjust_delta),
        "disclaimer": explain.DISCLAIMER,
        "usedAI": False,  # 自由記述の解釈はまだ入れていない
        "adjust": adjust,
        "seed": seed,
    }
