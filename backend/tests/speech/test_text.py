"""Figures are put into words by code, so these say exactly what will be read.

No speaker has checked the words.
"""

import pytest

from app.features.speech.text import LANGUAGES, Unspeakable, number_words, spoken


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_number_to_a_hundred_has_its_own_words(language: str) -> None:
    said = [number_words(n, language) for n in range(101)]
    assert len(set(said)) == 101
    assert not any(c.isdigit() for words in said for c in words)


@pytest.mark.parametrize("language", LANGUAGES)
def test_different_figures_never_sound_the_same(language: str) -> None:
    """A wrong figure read aloud is worse than none. The Kannada library failed this."""
    numbers = [*range(3000), *range(3000, 1_000_000, 997), 100_083, 999_999_999]
    assert len({number_words(n, language) for n in numbers}) == len(set(numbers))


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_digit_is_left_in_an_answer(language: str) -> None:
    text = (
        "2024: Nashik 45.12%, 1,314.66 ham. -0.5 °C at 500 dbar, 19.5°N 72°E."
        " (2025) 12,34,567"
    )
    said = spoken(text, language)
    assert not any(c.isdigit() or c in "%°()" for c in said)
    assert "ham" not in said.split() and "dbar" not in said


def test_english_reads_figures_as_written() -> None:
    assert spoken("Stage of extraction 45.05%.", "en") == (
        "Stage of extraction forty five point zero five percent."
    )
    assert spoken("Total 1,314 ham.", "en") == (
        "Total one thousand three hundred and fourteen hectare metres."
    )


def test_hindi_and_marathi_decimals_are_read_digit_by_digit() -> None:
    assert spoken("45.12%", "hi") == "पैंतालीस दशमलव एक दो प्रतिशत"
    assert spoken("45.12%", "mr").split()[1:] == ["दशांश", "एक", "दोन", "टक्के"]


def test_kannada_says_percent_before_the_number() -> None:
    assert spoken("45%", "kn").startswith("ಶೇಕಡಾ ")


def test_a_year_range_is_not_read_as_a_minus() -> None:
    assert "minus" not in spoken("In 2023-24 and 2024-2025.", "en")
    assert spoken("-3 °C", "en") == "minus three degrees Celsius"


def test_a_figure_we_cannot_say_stops_the_reading() -> None:
    with pytest.raises(Unspeakable):
        spoken("1,234,567,890,123", "en")
