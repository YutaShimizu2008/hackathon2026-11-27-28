"""回答 → 性格特性 → 音楽の中間軸"""

# 5特性 × 3問 = 15問（質問文は API_CONTRACT.md）
QUESTION_TRAITS = {
    "q1": "openness",             # 新しい考え方や未知の体験に惹かれる
    "q2": "openness",             # 予想外の展開を面白いと感じる
    "q3": "openness",             # （逆）アートや物語の世界にはあまり興味がない
    "q4": "extraversion",         # 大勢の人と過ごすとエネルギーが湧く
    "q5": "extraversion",         # 初対面の人ともすぐに話せる
    "q6": "extraversion",         # （逆）休日は一人で静かに過ごしたい
    "q7": "conscientiousness",    # 予定や順序が整っていると安心する
    "q8": "conscientiousness",    # やると決めたことは最後までやり切る
    "q9": "conscientiousness",    # （逆）部屋や持ち物が散らかりがちだ
    "q10": "agreeableness",       # 人の感情や空気の変化によく気づく
    "q11": "agreeableness",       # 困っている人がいると放っておけない
    "q12": "agreeableness",       # （逆）人に合わせるより、自分のペースを優先する
    "q13": "emotionalStability",  # 嫌なことがあっても、すぐに気持ちを切り替えられる
    "q14": "emotionalStability",  # プレッシャーのかかる場面でも落ち着いていられる
    "q15": "emotionalStability",  # （逆）ささいなことで不安になりやすい
}

# 逆転項目（当てはまるほど特性が低い）。全部「はい」と答える人の偏りを抑えるために混ぜている
REVERSED_QUESTIONS = {"q3", "q6", "q9", "q12", "q15"}

TRAITS = ["openness", "extraversion", "conscientiousness", "agreeableness", "emotionalStability"]

# 性格特性 → 中間軸の重み（耳で聴いて調整してよい）
#   外向性 → 活動性・明るさ: 外向性とアップビートな音楽の関連（53か国の研究）
#   開放性 → 深さ・新奇性: 開放性と複雑で知的な音楽の関連（同上）
#   協調性 → 活動性↓・深さ↑: 共感性の高い人は穏やかで深い音楽を好む研究
#   誠実性 → 安定性、情緒安定性 → 明るさ: 論文の根拠はない創作上の仮説
TRAIT_TO_AXIS = {
    "arousal":   {"extraversion": 0.6, "agreeableness": -0.3},
    "valence":   {"extraversion": 0.4, "emotionalStability": 0.4},
    "depth":     {"openness": 0.6, "agreeableness": 0.3},
    "stability": {"conscientiousness": 0.7, "openness": -0.2},
    "novelty":   {"openness": 0.7, "conscientiousness": -0.3},
}


def _clamp(x: float) -> float:
    return min(1.0, max(0.0, x))


def answers_to_traits(answers: dict[str, int]) -> dict[str, float]:
    """5段階の回答（1〜5）から、5つの性格特性（0〜1）を出す。

    - 1 → 0.0、3 → 0.5、5 → 1.0 に変換。逆転項目は向きを逆にする
    - 同じ特性の質問は平均。1問も回答がない特性は 0.5
    - QUESTION_TRAITS にない質問IDは無視
    """
    scores: dict[str, list[float]] = {t: [] for t in TRAITS}
    for qid, value in answers.items():
        trait = QUESTION_TRAITS.get(qid)
        if trait is None:
            continue
        x = (value - 1) / 4
        if qid in REVERSED_QUESTIONS:
            x = 1 - x
        scores[trait].append(x)
    return {t: (sum(xs) / len(xs) if xs else 0.5) for t, xs in scores.items()}


def axis_contributions(traits: dict[str, float]) -> dict[str, dict[str, float]]:
    """各軸を、どの特性がどれだけ動かしたか（重み × (特性 - 0.5)）。"""
    return {
        axis: {t: w * (traits[t] - 0.5) for t, w in weights.items()}
        for axis, weights in TRAIT_TO_AXIS.items()
    }


def traits_to_axes(traits: dict[str, float]) -> dict[str, float]:
    """性格特性（0〜1）から中間軸5つ（0〜1）を出す。

    各軸 = 0.5 + Σ 重み × (特性 - 0.5)。0〜1 からはみ出したら収める。
    """
    return {
        axis: _clamp(0.5 + sum(parts.values()))
        for axis, parts in axis_contributions(traits).items()
    }
