"""A stand-in for the decision model, shared by several test files."""

from app.core.llm import Choice

DEFAULTS = {
    "request": "data",
    "language": "en",
    "domain": "groundwater",
    "intent": "value",
    "metric": "not_said",
    "ocean_intent": "profile",
    "ocean_metric": "temp_c",
    "group_by": "unit",
    "category": "none",
    "follow_up": "alone",
}


class FakeDecide:
    """Picks what the test says. A number is the confidence of that pick."""

    def __init__(self, **picks: object) -> None:
        self.picks = DEFAULTS | picks
        self.calls: list[tuple[str, dict]] = []

    def __call__(self, text: str, questions: dict) -> dict[str, Choice]:
        self.calls.append((text, questions))
        return {
            name: self._choice(self.picks[name], list(question["criteria"]))
            for name, question in questions.items()
        }

    @staticmethod
    def _choice(pick: object, options: list[str]) -> Choice:
        chances = dict.fromkeys(options, 0.0)
        chances |= pick if isinstance(pick, dict) else {pick: 1.0}
        assert set(chances) == set(options), "a pick that is not an option"
        best = max(chances, key=chances.get)
        return Choice(best, chances[best], chances)
