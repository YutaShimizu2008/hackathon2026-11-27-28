"""回答から結果のJSONまでを組み立てる"""
import random
from typing import Optional

import explain
import harmony
from personality import answers_to_traits, axis_contributions, traits_to_axes

# 再生成ボタン: どの軸をどれだけ動かすか
ADJUSTMENTS = {
    "brighter": {"valence": 0.25},
    "surprising": {"novelty": 0.3},
    "calmer": {"arousal": -0.25, "stability": 0.1},
}


def apply_adjust(axes: dict[str, float], adjust: Optional[str]) -> tuple[dict[str, float], dict[str, float]]:
    delta = ADJUSTMENTS.get(adjust or "", {})
    out = dict(axes)
    for axis, d in delta.items():
        out[axis] = min(1.0, max(0.0, out[axis] + d))
    return out, {a: out[a] - axes[a] for a in delta}


def build_response(answers: dict[str, int], free_text: Optional[str] = None,
                   seed: Optional[int] = None, adjust: Optional[str] = None) -> dict:
    if seed is None:
        seed = random.SystemRandom().randint(0, 2**31 - 1)
    rng = random.Random(seed)

    traits = answers_to_traits(answers)
    base_axes = traits_to_axes(traits)
    axes, adjust_delta = apply_adjust(base_axes, adjust)
    prog = harmony.generate(axes, rng)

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
