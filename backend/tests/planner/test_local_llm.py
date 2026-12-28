import pytest

from app.core import local_llm
from app.core.llm import Choice, LLMError
from app.core.planner_prompt import answer_line
from app.features.planner import choices

QUESTIONS = choices.questions(follow_up=False)


def _answers(confidence: float) -> dict[str, Choice]:
    return {
        name: Choice(first, confidence, {first: confidence})
        for name, q in QUESTIONS.items()
        for first in [next(iter(q["criteria"]))]
    }


def _hosted(text: str, questions: dict) -> dict:
    return {"from": "hosted"}


def test_a_sure_local_answer_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(local_llm, "choose", lambda *a: _answers(0.9))
    assert local_llm.decide("x", QUESTIONS, _hosted) == _answers(0.9)


@pytest.mark.parametrize("broken", [True, False])
def test_an_unsure_or_broken_model_falls_back(
    monkeypatch: pytest.MonkeyPatch, broken: bool
) -> None:
    def choose(*args: object) -> dict:
        if broken:
            raise OSError("no model")
        return _answers(0.3)

    monkeypatch.setattr(local_llm, "choose", choose)
    assert local_llm.decide("x", QUESTIONS, _hosted) == {"from": "hosted"}


def test_unsure_is_kept_when_the_hosted_model_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def down(text: str, questions: dict) -> dict:
        raise LLMError("down")

    monkeypatch.setattr(local_llm, "choose", lambda *a: _answers(0.3))
    assert local_llm.decide("x", QUESTIONS, down) == _answers(0.3)


def test_the_line_has_one_letter_for_each_question() -> None:
    line = answer_line(QUESTIONS, {"domain": "ocean"})
    assert " domain=B" in line and line.count("=") == len(QUESTIONS)
