"""性格特性と中間軸の計算のテスト（15問・逆転項目あり）"""
import pytest

from personality import (
    QUESTION_TRAITS,
    REVERSED_QUESTIONS,
    TRAIT_TO_AXIS,
    TRAITS,
    answers_to_traits,
    traits_to_axes,
)

ALL_THREE = {f"q{i}": 3 for i in range(1, 16)}
ALL_FIVE = {f"q{i}": 5 for i in range(1, 16)}
ALL_ONE = {f"q{i}": 1 for i in range(1, 16)}


# ---------- 表そのもの ----------

def test_fifteen_questions_three_per_trait():
    assert len(QUESTION_TRAITS) == 15
    for t in TRAITS:
        assert list(QUESTION_TRAITS.values()).count(t) == 3, f"{t} が3問になっていない"


def test_one_reversed_question_per_trait():
    assert sorted(QUESTION_TRAITS[q] for q in REVERSED_QUESTIONS) == sorted(TRAITS)


# ---------- answers_to_traits ----------

def test_returns_all_five_traits():
    traits = answers_to_traits(ALL_THREE)
    assert set(traits) == set(TRAITS)


def test_middle_answer_means_neutral():
    # 全部「3（どちらでもない）」なら、逆転項目も3のままなので全特性が0.5
    traits = answers_to_traits(ALL_THREE)
    for t in TRAITS:
        assert traits[t] == pytest.approx(0.5)


def test_scale_is_zero_to_one():
    # 1 → 0.0、5 → 1.0 に変換される
    assert answers_to_traits({"q1": 5, "q2": 5})["openness"] == pytest.approx(1.0)
    assert answers_to_traits({"q1": 1, "q2": 1})["openness"] == pytest.approx(0.0)


def test_reversed_question_flips_direction():
    # q3（アートや物語にあまり興味がない）は逆転項目
    assert answers_to_traits({"q3": 5})["openness"] == pytest.approx(0.0)
    assert answers_to_traits({"q3": 1})["openness"] == pytest.approx(1.0)
    # 開放性が一番高い人の答え方: q1=5, q2=5, q3=1
    assert answers_to_traits({"q1": 5, "q2": 5, "q3": 1})["openness"] == pytest.approx(1.0)


def test_multiple_questions_are_averaged():
    assert answers_to_traits({"q1": 5, "q2": 1})["openness"] == pytest.approx(0.5)
    # 5 → 1.0、4 → 0.75、3（逆転でも0.5）→ 平均 0.75
    assert answers_to_traits({"q7": 5, "q8": 4, "q9": 3})["conscientiousness"] == pytest.approx(0.75)


def test_saying_yes_to_everything_is_not_extreme():
    # 全部「5」と答えても、逆転項目があるので各特性は (1 + 1 + 0) / 3 ≒ 0.67 に収まる
    traits = answers_to_traits(ALL_FIVE)
    for t in TRAITS:
        assert traits[t] == pytest.approx(2 / 3)


def test_trait_without_answers_is_neutral():
    # 1問も答えていない特性は0.5
    assert answers_to_traits({"q1": 5})["emotionalStability"] == pytest.approx(0.5)


def test_missing_answer_is_skipped():
    # q4, q6 が送られてこなくても、q5 だけで外向性を出す
    assert answers_to_traits({"q5": 5})["extraversion"] == pytest.approx(1.0)


def test_unknown_question_is_ignored():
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
    assert traits_to_axes(neutral_traits(extraversion=1.0))["arousal"] > 0.5
    open_axes = traits_to_axes(neutral_traits(openness=1.0))
    assert open_axes["novelty"] > 0.5
    assert open_axes["depth"] > 0.5
    tidy_axes = traits_to_axes(neutral_traits(conscientiousness=1.0))
    assert tidy_axes["stability"] > 0.5
    assert tidy_axes["novelty"] < 0.5
    assert traits_to_axes(neutral_traits(emotionalStability=1.0))["valence"] > 0.5


def test_exact_value_uses_centered_weights():
    # 0.5 + 0.6*(1.0-0.5) + (-0.3)*(0.0-0.5) = 0.5 + 0.3 + 0.15 = 0.95
    axes = traits_to_axes(neutral_traits(extraversion=1.0, agreeableness=0.0))
    assert axes["arousal"] == pytest.approx(0.95)


def test_contrasting_people_get_different_music():
    quiet = {**ALL_THREE, "q4": 1, "q5": 1, "q6": 5, "q10": 5, "q11": 5, "q12": 1}
    lively = {**ALL_THREE, "q4": 5, "q5": 5, "q6": 1, "q10": 2, "q11": 2, "q12": 4}
    a = traits_to_axes(answers_to_traits(quiet))
    b = traits_to_axes(answers_to_traits(lively))
    assert b["arousal"] - a["arousal"] > 0.3
