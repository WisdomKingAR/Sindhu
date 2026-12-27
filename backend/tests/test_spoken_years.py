import pytest

from app.features.planner.words import spoken_years, years


@pytest.mark.parametrize(
    ("said", "year"),
    [
        ("दो हज़ार पच्चीस में पुणे ज़िले में", 2025),
        ("दो हज\u093cार चौबीस में", 2024),
        ("दो ह\u095bार तेईस में", 2023),
        ("दो हजार पंद्रह का स्तर", 2015),
        ("दोन हजार पंचवीस मध्ये पुणे", 2025),
        ("दोन हजार चोवीसमध्ये", 2024),
        ("दो हज़ार तीस?", 2030),
    ],
)
def test_a_year_said_in_words_is_read(said: str, year: int) -> None:
    assert years(spoken_years(said)) == [year]


@pytest.mark.parametrize(
    "said",
    ["दो हज़ार हेक्टेयर मीटर", "दो हज़ार पाँच सौ", "दोन हजार पाच शे", "पच्चीस तालुके"],
)
def test_other_numbers_are_left_alone(said: str) -> None:
    assert spoken_years(said) == said
