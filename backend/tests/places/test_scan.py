"""Finding place names inside whole questions, against the real alias list."""

import json
from pathlib import Path

import pytest

from app.features.places.matcher import PlaceIndex, match_place
from app.features.places.roman import roman, sound
from app.features.places.scan import find_places

DEV_FILE = Path(__file__).parents[1] / "dev_questions.jsonl"


def found(index: PlaceIndex, question: str) -> list[str]:
    """What the question names, after matching: 'district Pune', 'outside', ..."""
    names = []
    for place in find_places(index, question):
        match = match_place(index, place)
        if match.place is None:
            names.append(match.status)
        else:
            names.append(f"{match.place.level} {match.place.name}")
    return names


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Is Pune safe?", ["district Pune"]),
        ("Pune's groundwater", ["district Pune"]),
        (
            "Compare Ahilya Nagar with Mumbai Suburban",
            ["district Ahilyanagar", "district Mumbai Sub"],
        ),
        ("पुणे जिल्ह्यात", ["district Pune"]),
        ("पुण्यात पाणी किती?", ["district Pune"]),
        ("ठाण्याचा उपसा", ["district Thane"]),
        ("साताऱ्यातील उपसा", ["district Satara"]),
        ("लातुरात आणि लातूरमध्ये", ["district Latur"]),
        ("कोल्हापुरातील उपसा", ["district Kolhapur"]),
        ("अकोल्यात", ["district Akola"]),
        ("गढ़चिरौली में", ["district Gadchiroli"]),
        ("nashikmadhe pani", ["district Nashik"]),
        ("punyat kiti pani aahe", ["district Pune"]),
        ("laturchi patli", ["district Latur"]),
        ("संपूर्ण महाराष्ट्रात", ["state Maharashtra"]),
        ("Pune in Maharashtra", ["district Pune"]),
        ("महाराष्ट्रातील पुणे आणि सातारा", ["district Pune", "district Satara"]),
        ("Compare Pune with Maharashtra", ["district Pune", "state Maharashtra"]),
        ("Pune and Goa", ["district Pune", "outside"]),
        ("Is Latur taluka safe?", ["unit Latur"]),
        ("Compare Latur taluka and Nanded district", ["unit Latur", "district Nanded"]),
        ("लातूर तालुक्यात", ["unit Latur"]),
        ("List the talukas of Latur", ["district Latur"]),
        ("Ratnagri ka recharge", ["district Ratnagiri"]),
    ],
)
def test_names_in_a_sentence(
    index: PlaceIndex, question: str, expected: list[str]
) -> None:
    assert found(index, question) == expected


@pytest.mark.parametrize(
    ("question", "unit", "district"),
    [
        ("बारामती तालुक्यात", "Baramati", "Pune"),
        ("फलटणमध्ये किती उपसा?", "Phaltan", "Satara"),
        ("इंदापुरात पाणी", "Indapur", "Pune"),
        ("कोपरगावची पातळी", "Kopargaon", "Ahilyanagar"),
        ("Karjat taluka in Raigad district", "Karjat", "Raigad"),
        ("रायगड जिल्ह्यातील कर्जत तालुका", "Karjat", "Raigad"),
        ("Malegaon, Washim", "Malegaon", "Washim"),
        ("Is Jat overexploited?", "Jat", "Sangli"),
        ("jat taluka mein pani", "Jat", "Sangli"),
    ],
)
def test_talukas(index: PlaceIndex, question: str, unit: str, district: str) -> None:
    places = find_places(index, question)
    assert len(places) == 1
    match = match_place(index, places[0])
    assert match.place is not None
    assert (match.place.name, match.place.district) == (unit, district)


def test_two_places_joined_by_and_are_not_merged(index: PlaceIndex) -> None:
    assert found(index, "Baramati and Pune") == ["unit Baramati", "district Pune"]


def test_repeated_taluka_is_still_ambiguous(index: PlaceIndex) -> None:
    assert found(index, "कर्जत तालुका सुरक्षित आहे का?") == ["ambiguous"]


@pytest.mark.parametrize(
    "question", ["Kerala groundwater", "गुजरात में पानी", "गोव्यात पाणी", "Goa"]
)
def test_other_states_are_outside(index: PlaceIndex, question: str) -> None:
    assert found(index, question) == ["outside"]


@pytest.mark.parametrize("question", ["Is Foobar taluka safe?", "फूबार तालुक्यात"])
def test_an_unknown_name_is_kept_so_we_can_say_so(
    index: PlaceIndex, question: str
) -> None:
    assert found(index, question) == ["unknown"]


@pytest.mark.parametrize(
    "question",
    [
        "Which taluka has the highest stage?",
        "a man with a pen is in this district",
        "किस जिले में सबसे ज़्यादा दोहन है?",
        "कोणत्या तालुक्यात पाणी कमी आहे?",
        "kis jile mein pani kam hai",
        "माझ्या गावात पाणी किती खोल आहे?",
        "नगर परिषद और कल्याण योजना",
        "How warm is the Arabian Sea in May?",
    ],
)
def test_ordinary_words_are_not_places(index: PlaceIndex, question: str) -> None:
    assert found(index, question) == []


def test_every_dev_question_gives_its_places(index: PlaceIndex) -> None:
    """The scan alone, with no model. Rows without expected places are skipped."""
    for line in DEV_FILE.read_text("utf-8").splitlines():
        row = json.loads(line)
        expected = [
            f"{p['level']} {p['name']}" for p in row["expect"].get("places") or []
        ]
        if expected and "state Maharashtra" not in expected:
            assert found(index, row["q"]) == expected, row["id"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("फलटण", "phaltan"),
        ("पंढरपूर", "pandharpur"),
        ("संगमनेर", "sangamner"),
        ("अंबड", "ambad"),
    ],
)
def test_roman(text: str, expected: str) -> None:
    assert roman(text) == expected


@pytest.mark.parametrize(
    ("devanagari", "latin"),
    [
        ("बारामती", "Baramati"),
        ("मालेगाव", "Malegaon"),
        ("कोपरगांव", "Kopargaon"),
        ("वाई", "Wai"),
        ("जुन्नर", "Junnar"),
    ],
)
def test_same_sound(devanagari: str, latin: str) -> None:
    assert sound(devanagari) == sound(latin)
