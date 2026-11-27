"""ステップ2の答え合わせ用テスト。

personality.py の2つの関数を書いたら `pytest tests/test_personality.py` で確認する。
テストの中身を見ながら書いてもいいけど、まずは見ないで書いてみるのがおすすめ。
"""
import pytest

from personality import TRAITS, TRAIT_TO_AXIS, answers_to_traits, traits_to_axes

ALL_THREE = {f"q{i}": 3 for i in range(1, 7)}
ALL_FIVE = {f"q{i}": 5 for i in range(1, 7)}
ALL_ONE = {f"q{i}": 1 for i in range(1, 7)}


# ---------- answers_to_traits ----------

def test_returns_all_five_traits():
    traits = answers_to_traits(ALL_THREE)
    assert set(traits) == set(TRAITS)


def test_middle_answer_means_neutral():
    # 全部「3（どちらでもない）」なら、全特性が真ん中の0.5
    traits = answers_to_traits(ALL_THREE)
    for t in TRAITS:
        assert traits[t] == pytest.approx(0.5)


def test_scale_is_zero_to_one():
    # 1 → 0.0、5 → 1.0 に変換される
    assert answers_to_traits({"q1": 5, "q5": 5})["openness"] == pytest.approx(1.0)
    assert answers_to_traits({"q1": 1, "q5": 1})["openness"] == pytest.approx(0.0)


def test_multiple_questions_are_averaged():
    # 開放性は q1 と q5 の2問。5と1なら平均で0.5
    assert answers_to_traits({"q1": 5, "q5": 1})["openness"] == pytest.approx(0.5)
    # 4 → 0.75、2 → 0.25 で平均0.5
    assert answers_to_traits({"q2": 4, "q6": 2})["extraversion"] == pytest.approx(0.5)


def test_trait_without_questions_is_neutral():
    # 情緒安定性を測る質問はまだないので、0.5（中立）にする
    assert answers_to_traits(ALL_FIVE)["emotionalStability"] == pytest.approx(0.5)


def test_missing_answer_is_skipped():
    # q2 が送られてこなくても、q6 だけで外向性を出す
    assert answers_to_traits({"q6": 5})["extraversion"] == pytest.approx(1.0)
    # 1問も答えていない特性は0.5
    assert answers_to_traits({"q6": 5})["openness"] == pytest.approx(0.5)


def test_unknown_question_is_ignored():
    # 知らない質問IDが来ても落ちない
    traits = answers_to_traits({"q1": 5, "q99": 1})
    assert traits["openness"] == pytest.approx(1.0)


# ---------- traits_to_axes ----------

def neutral_traits(**overrides):
    traits = {t: 0.5 for t in TRAITS}
    traits.update(overrides)
    return traits


def test_returns_all_five_axes():
    axes = traits_to_axes(neutral_traits())
    assert set(axes) == set(TRAIT_TO_AXIS)


def test_neutral_person_gives_neutral_axes():
    # 全特性が0.5の人は、全軸も0.5
    axes = traits_to_axes(neutral_traits())
    for a in axes:
        assert axes[a] == pytest.approx(0.5)


def test_axes_stay_between_zero_and_one():
    for traits in (answers_to_traits(ALL_FIVE), answers_to_traits(ALL_ONE),
                   neutral_traits(openness=1.0, conscientiousness=0.0),
                   neutral_traits(extraversion=1.0, agreeableness=0.0)):
        for a, v in traits_to_axes(traits).items():
            assert 0.0 <= v <= 1.0, f"{a} が範囲外: {v}"


def test_directions_match_the_table():
    # 外向的な人ほど活動性が高い
    assert traits_to_axes(neutral_traits(extraversion=1.0))["arousal"] > 0.5
    # 開放的な人ほど新奇性と深さが高い
    open_axes = traits_to_axes(neutral_traits(openness=1.0))
    assert open_axes["novelty"] > 0.5
    assert open_axes["depth"] > 0.5
    # 誠実性が高い人ほど安定性が高く、新奇性は低い
    tidy_axes = traits_to_axes(neutral_traits(conscientiousness=1.0))
    assert tidy_axes["stability"] > 0.5
    assert tidy_axes["novelty"] < 0.5


def test_exact_value_uses_centered_weights():
    # 0.5 + 0.6*(1.0-0.5) + (-0.3)*(0.0-0.5) = 0.5 + 0.3 + 0.15 = 0.95
    axes = traits_to_axes(neutral_traits(extraversion=1.0, agreeableness=0.0))
    assert axes["arousal"] == pytest.approx(0.95)


def test_contrasting_people_get_different_music():
    quiet = {"q1": 4, "q2": 1, "q3": 4, "q4": 5, "q5": 4, "q6": 1}
    lively = {"q1": 3, "q2": 5, "q3": 2, "q4": 2, "q5": 5, "q6": 5}
    a = traits_to_axes(answers_to_traits(quiet))
    b = traits_to_axes(answers_to_traits(lively))
    assert b["arousal"] - a["arousal"] > 0.3
