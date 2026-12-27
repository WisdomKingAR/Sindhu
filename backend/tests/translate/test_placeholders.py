import pytest

from app.features.translate.placeholders import mask, restore

NAMES = ["Jalgaon", "Nashik", "Raver", "Yawal", "Mumbai", "Mumbai Suburban"]
SENTENCE = "In the 2024 assessment, Nashik district: stage of extraction -45.12%."


def test_no_figure_and_no_name_reaches_the_translator() -> None:
    masked = mask(SENTENCE, NAMES)
    assert masked.text == (
        "In the <ID1> assessment, <ID2> district: stage of extraction <ID3>."
    )
    assert masked.values == ["2024", "Nashik", "-45.12%"]


def test_units_stay_with_their_figure_and_long_names_win() -> None:
    masked = mask("Mumbai Suburban: 1,314.66 ham, 28.4 °C at 500 dbar.", NAMES)
    assert masked.values == ["Mumbai Suburban", "1,314.66 ham", "28.4 °C", "500 dbar"]


def test_a_date_is_one_placeholder() -> None:
    masked = mask("From 2025-01-01 to 2025-12-31.")
    assert masked.values == ["2025-01-01", "2025-12-31"]


def test_a_list_is_one_placeholder() -> None:
    text = "In Jalgaon, highest first: Raver (135.34%), Yawal (109.48%)."
    masked = mask(text, NAMES)
    assert masked.text == "In <ID1>, highest first: <ID2>."
    assert masked.values == ["Jalgaon", "Raver (135.34%), Yawal (109.48%)"]


@pytest.mark.parametrize(
    "translated",
    [
        "<ID1> में <ID2>, <ID3>",
        "<ID1 में <ID2, <ID3",  # the model cannot always write the closing mark
        "<ID1′ में <ID2′, <ID3′",
    ],
)
def test_restore_puts_every_value_back(translated: str) -> None:
    out = restore(translated, ["2024", "Nashik", "45%"])
    assert out == "2024 में Nashik, 45%"


@pytest.mark.parametrize(
    "translated",
    [
        "<ID1> <ID2>",  # one missing
        "<ID1> <ID3> <ID2>",  # two have changed places
        "<ID1> <ID2> <ID3> <ID3>",  # one twice
        "<ID1> <ID2> <ID4>",  # one altered
        "<ID1> <ID2> <ID3> 7",  # a figure of the translator's own
        "<ID1> <ID2> <ID3> ७",
        "<ID1> <ID2> ID3",  # no longer a placeholder
        "<ID1> <ID2> <ID3> <",
    ],
)
def test_anything_lost_or_altered_is_refused(translated: str) -> None:
    assert restore(translated, ["2024", "Nashik", "45%"]) is None
