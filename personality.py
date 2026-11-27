"""ステップ2: 回答 → 性格特徴 → 音楽の中間軸

ここはゆうたが書く。表（辞書）は用意済みなので、2つの関数の中身を書く。
答え合わせ: pytest tests/test_personality.py
"""

# どの質問がどの性格特性を測っているか（質問文は API_CONTRACT.md を参照）
QUESTION_TRAITS = {
    "q1": "openness",           # 新しい考え方や未知の体験に惹かれる
    "q2": "extraversion",       # 大勢の人と過ごすとエネルギーが湧く
    "q3": "conscientiousness",  # 予定や順序が整っていると安心する
    "q4": "agreeableness",      # 人の感情や空気の変化によく気づく
    "q5": "openness",           # 予想外の展開を面白いと感じる
    "q6": "extraversion",       # 初対面の人ともすぐに話せる
}

TRAITS = ["openness", "extraversion", "conscientiousness", "agreeableness", "emotionalStability"]

# 性格特性 → 音楽の中間軸の重み（仮。あとで耳で聴いて調整していい）
# 根拠:
#   外向性 → 活動性・明るさ: 53か国の研究（外向性とアップビートな音楽の関連）
#   開放性 → 深さ・新奇性: 同上（開放性と複雑で知的な音楽の関連）
#   協調性 → 活動性を下げ、深さを上げる: 共感性の高い人は穏やかで深い音楽を好む研究
#   誠実性 → 安定性: 論文の根拠はない。「整っていると安心」を音にした創作上の仮説
#   情緒安定性 → 明るさ: これも創作上の仮説（今は測る質問がないので常に0.5）
TRAIT_TO_AXIS = {
    "arousal":   {"extraversion": 0.6, "agreeableness": -0.3},
    "valence":   {"extraversion": 0.4, "emotionalStability": 0.4},
    "depth":     {"openness": 0.6, "agreeableness": 0.3},
    "stability": {"conscientiousness": 0.7, "openness": -0.2},
    "novelty":   {"openness": 0.7, "conscientiousness": -0.3},
}


def answers_to_traits(answers: dict[str, int]) -> dict[str, float]:
    """5段階の回答（1〜5）から、5つの性格特性（0〜1）を出す。

    ルール:
    - 回答を 0〜1 に変換する（1 → 0.0、3 → 0.5、5 → 1.0）
    - 同じ特性を測る質問が複数あれば平均する
    - 1問も回答がない特性は 0.5（中立）にする
    - QUESTION_TRAITS にない質問IDは無視する

    例: {"q1": 5, "q5": 1} → openness は (1.0 + 0.0) / 2 = 0.5
    """
    raise NotImplementedError("ここを書く")


def traits_to_axes(traits: dict[str, float]) -> dict[str, float]:
    """性格特性（0〜1）から、音楽の中間軸5つ（0〜1）を出す。

    ルール:
    - 各軸は「0.5 + Σ 重み × (特性 - 0.5)」で計算する（重みは TRAIT_TO_AXIS）
    - 結果が 0〜1 からはみ出したら、0 か 1 に収める

    例: 外向性 1.0、協調性 0.0、他は 0.5 のとき
        arousal = 0.5 + 0.6 × (1.0 - 0.5) + (-0.3) × (0.0 - 0.5) = 0.95
    """
    raise NotImplementedError("ここを書く")
