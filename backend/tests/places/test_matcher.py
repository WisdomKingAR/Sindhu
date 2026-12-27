"""Place matching against the real alias list. No network."""

import pytest

from app.core.schema import Place
from app.features.places.matcher import PlaceIndex, match_place


def find(index: PlaceIndex, name: str, level: str = "district", **extra: object):
    said_unit = bool(extra.pop("said_unit", True))
    place = Place(level=level, name=name, state=extra.pop("state", None), **extra)
    return match_place(index, place, said_unit=said_unit)


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("Nashik", "Nashik"),
        ("nasik", "Nashik"),
        ("नाशिक", "Nashik"),
        ("नासिक", "Nashik"),
        ("पुणे", "Pune"),
        ("Ahmednagar", "Ahilyanagar"),
        ("Ahilya  Nagar", "Ahilyanagar"),
        ("औरंगाबाद", "Chhatrapati Sambhajinagar"),  # same sound as Aurangabad
        ("बनारस", None),
        ("ग\u095dचिरौली", "Gadchiroli"),  # ढ़ typed as one letter
        ("गढ\u093cचिरौली", "Gadchiroli"),  # ढ़ typed as letter plus dot
    ],
)
def test_district_spellings(
    index: PlaceIndex, typed: str, expected: str | None
) -> None:
    match = find(index, typed)
    if expected is None:
        assert match.status == "unknown"
    else:
        assert match.status == "ok"
        assert match.place == Place(
            level="district", name=expected, state="Maharashtra"
        )


def test_state_in_devanagari(index: PlaceIndex) -> None:
    match = find(index, "महाराष्ट्र", level="state")
    assert match.place == Place(level="state", name="Maharashtra", state="Maharashtra")


def test_karjat_is_in_two_districts(index: PlaceIndex) -> None:
    match = find(index, "Karjat", level="unit")
    assert match.status == "ambiguous"
    assert {p.district for p in match.options} == {"Ahilyanagar", "Raigad"}


@pytest.mark.parametrize("district", ["Raigad", "रायगड"])
def test_karjat_with_its_district(index: PlaceIndex, district: str) -> None:
    match = find(index, "Karjat", level="unit", district=district)
    assert match.status == "ok"
    assert match.place == Place(
        level="unit", name="Karjat", state="Maharashtra", district="Raigad"
    )


def test_wrong_district_is_not_ignored(index: PlaceIndex) -> None:
    match = find(index, "Karjat", level="unit", district="Pune")
    assert match.status == "ambiguous"
    assert match.place is None


def test_bare_name_means_the_district(index: PlaceIndex) -> None:
    match = find(index, "Latur", level="unit", said_unit=False)
    assert match.place == Place(level="district", name="Latur", state="Maharashtra")
    assert match.also_unit


def test_named_taluka_stays_a_taluka(index: PlaceIndex) -> None:
    match = find(index, "लातूर", level="unit")
    assert match.place == Place(
        level="unit", name="Latur", state="Maharashtra", district="Latur"
    )


@pytest.mark.parametrize(
    ("typed", "unit", "district"),
    [("Nashik", "Nasik", "Nashik"), ("यवतमाळ", "Yeotmal", "Yavatmal")],
)
def test_taluka_the_report_spells_differently(
    index: PlaceIndex, typed: str, unit: str, district: str
) -> None:
    match = find(index, typed, level="unit")
    assert match.place == Place(
        level="unit", name=unit, state="Maharashtra", district=district
    )


def test_taluka_that_is_split_is_not_swapped_for_the_district(
    index: PlaceIndex,
) -> None:
    match = find(index, "Nagpur", level="unit")
    assert match.status == "unknown"
    assert {"Nagpur Rural", "Nagpur Urban"} <= {p.name for p in match.options}


def test_taluka_labelled_as_a_district_is_still_found(index: PlaceIndex) -> None:
    match = find(index, "Baramati")
    assert match.place is not None
    assert (match.place.level, match.place.district) == ("unit", "Pune")


@pytest.mark.parametrize(
    ("typed", "expected"),
    [("Kolhapoor", None), ("Ahmednager", "Ahilyanagar"), ("Ratnagri", "Ratnagiri")],
)
def test_only_close_misspellings_are_accepted(
    index: PlaceIndex, typed: str, expected: str | None
) -> None:
    match = find(index, typed)
    if expected:
        assert match.place is not None
        assert match.place.name == expected
        assert match.guessed
    else:
        assert match.status == "unknown"
        assert match.options[0].name == "Kolhapur"


def test_short_near_miss_is_offered_not_assumed(index: PlaceIndex) -> None:
    # Vashi (Navi Mumbai) is one letter from Vashim, a different district.
    match = find(index, "Vashi")
    assert match.status == "unknown"
    assert 1 <= len(match.options) <= 3


def test_taluka_in_devanagari_is_matched_by_sound(index: PlaceIndex) -> None:
    match = find(index, "मालेगाव", level="unit")
    assert match.status == "ambiguous"
    assert {p.district for p in match.options} == {"Nashik", "Washim"}
    match = find(index, "बारामती", level="unit")
    assert match.place is not None
    assert match.place.name == "Baramati"
    assert match.guessed  # so the answer says how it was read


def test_two_spellings_of_one_sound_ask(index: PlaceIndex) -> None:
    match = find(index, "सेलू", level="unit")
    assert match.status == "ambiguous"
    assert {p.name for p in match.options} == {"Selu", "Seloo"}


def test_irregular_spelling_is_not_guessed(index: PlaceIndex) -> None:
    # जावळी is Jaoli in the report. We ask instead of guessing.
    assert find(index, "जावळी", level="unit").status == "unknown"


def test_other_state_is_outside(index: PlaceIndex) -> None:
    assert find(index, "Panaji", state="Goa").status == "outside"
    assert find(index, "Kerala", level="state").status == "outside"


def test_sql_in_a_name_matches_nothing(index: PlaceIndex) -> None:
    match = find(index, "Nashik'; DROP TABLE unit;--")
    assert match.status == "unknown"
