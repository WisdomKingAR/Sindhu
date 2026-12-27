"""Loading and safety rules, with a fake model."""

from pathlib import Path

from app.features.translate.service import LANGUAGES, Translator

ENGLISH = "In the 2024 assessment, Nashik district is Safe. Stage 45.12%."


class Fake:
    """A model that keeps the placeholders and writes its own words around them."""

    def __init__(self) -> None:
        self.loads = 0
        self.seen: list[str] = []
        self.output = lambda sentence: f"અનુ {sentence}"

    def load(self, folder: Path):
        self.loads += 1

        def run(sentences: list[str], language: str) -> list[str]:
            self.seen += sentences
            return [self.output(s) for s in sentences]

        return run


def translator(fake: Fake, **changes: object) -> Translator:
    settings = {
        "enabled": True,
        "find": lambda: Path("."),
        "load": fake.load,
        "libraries": lambda: True,
    }
    return Translator(**(settings | changes))


def test_offered_only_when_installed_and_downloaded() -> None:
    fake = Fake()
    assert translator(fake).languages() == list(LANGUAGES)
    assert translator(fake, enabled=False).languages() == []
    assert translator(fake, find=lambda: None).languages() == []
    assert translator(fake, libraries=lambda: False).languages() == []
    assert fake.loads == 0


def test_the_model_sees_no_figure_and_no_name() -> None:
    fake = Fake()
    out = translator(fake).answer(ENGLISH, "gu", ["Nashik"])
    assert fake.seen == [
        "In the <ID1> assessment, <ID2> district is Safe.",
        "Stage <ID1>.",
    ]
    assert out == (
        "અનુ In the 2024 assessment, Nashik district is Safe. અનુ Stage 45.12%."
    )


def test_one_lost_placeholder_drops_the_whole_translation() -> None:
    fake = Fake()
    fake.output = lambda s: s.replace("<ID2>", "")
    assert translator(fake).answer(ENGLISH, "gu", ["Nashik"]) is None


def test_loads_once_and_again_after_release() -> None:
    fake, freed = Fake(), []
    used = translator(fake, before_load=lambda: freed.append(True))
    used.answer("Safe.", "gu", [])
    used.answer("Safe.", "kn", [])
    used.release()
    used.answer("Safe.", "ml", [])
    assert fake.loads == 2 and len(freed) == 2


def test_a_model_that_cannot_load_is_not_offered_again(caplog) -> None:
    def broken(folder: Path):
        raise RuntimeError("secret sentence")

    used = translator(Fake(), load=broken)
    assert used.answer("Safe.", "gu", []) is None
    assert used.languages() == []
    assert "RuntimeError" in caplog.text and "secret" not in caplog.text


def test_other_languages_are_not_attempted() -> None:
    fake = Fake()
    assert translator(fake).answer("Safe.", "hi", []) is None
    assert fake.loads == 0
