"""Finding place names inside whole questions, against the real alias list."""

import json
from pathlib import Path

import pytest

from app.features.places.matcher import PlaceIndex, match_place, to_place
from app.features.places.roman import roman, sound
from app.features.places.scan import find_places, scan
from app.features.planner.result import button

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


@pytest.mark.parametrize("language", ["en", "hi", "mr"])
def test_every_button_names_its_own_place(index: PlaceIndex, language: str) -> None:
    """All 359 talukas and 36 districts, typed back exactly as we offer them."""
    places = {to_place(a).model_dump_json(): to_place(a) for _, a in index.rows}
    talukas = [p for p in places.values() if p.level == "unit"]
    assert len(talukas) == 359
    wrong = []
    for place in places.values():
        text = button(place, language)
        said = scan(index, text)
        got = [match_place(index, p).place for p in said.places]
        if got != [place] or not said.only_place:
            wrong.append((text, got))
    assert wrong == []


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("अहमदनगर जिल्ह्यात पाणी किती?", "Ahilyanagar"),
        ("उस्मानाबादमध्ये किती उपसा?", "Dharashiv"),
        ("औरंगाबाद में दोहन का स्तर", "Chhatrapati Sambhajinagar"),
        ("बुलडाण्यात पाणी सुरक्षित आहे का?", "Buldhana"),
        ("सताऱ्यात किती उपसा?", "Satara"),
        ("सतारा में पानी", "Satara"),
        ("खंडाळ्यात पाणी", "Khandala"),
    ],
)
def test_old_names_and_case_endings(
    index: PlaceIndex, question: str, expected: str
) -> None:
    place = match_place(index, find_places(index, question)[0]).place
    assert place is not None and place.name == expected


def test_indore_is_not_read_as_indapur(index: PlaceIndex) -> None:
    assert found(index, "इंदौर में भूजल का स्तर कितना है?") == ["unknown"]


@pytest.mark.parametrize(
    "question",
    [
        "Show me a list of over-exploited talukas for farmers",
        "Which districts are in danger?",
        "WHICH TALUKAS ARE CRITICAL",
        "Which Talukas Are Critical",
        "Which industrial areas use most water?",
        "Please rank all talukas from highest to lowest",
        "कोणत्या जिल्ह्यांमध्ये भूजल धोक्यात आहे?",
        "भूजल पुनर्भरण के हिसाब से जिलों की सूची दिखाइए",
        "राज्यातील अतिशोषित तालुक्यांची यादी द्या",
        "kontya talukyat pani sarvat kami aahe",
        "farming ke liye sabse zyada pani kahan use hota hai",
        "How does salinity vary with depth in the monsoon?",
    ],
)
def test_a_statewide_question_has_no_unread_name(
    index: PlaceIndex, question: str
) -> None:
    said = scan(index, question)
    assert (said.places, said.ignored) == ([], [])


@pytest.mark.parametrize(
    ("question", "typed"),
    [
        ("which talukas in jalgoan are over exploted", "jalgoan"),
        ("wich talukas in jalgoan are over exploted", "jalgoan"),
        ("how is nashk", "nashk"),
    ],
)
def test_a_misspelt_district_is_asked_about_not_dropped(
    index: PlaceIndex, question: str, typed: str
) -> None:
    result = scan(index, question)
    assert [place.name for place in result.places] == [typed]
    assert match_place(index, result.places[0]).status == "unknown"


@pytest.mark.parametrize(
    "question",
    [
        "समुद्राचे तापमान कसे बदलले हे सांगू शकाल का",
        "अरबी समुद्रात फ्लोट कुठे होते हे पाहता येईल का",
        "मैं समुद्र विज्ञान का छात्र हूँ, तापमान बताइए",
    ],
)
def test_everyday_words_are_not_read_as_places(index, question: str) -> None:
    assert find_places(index, question) == []


@pytest.mark.parametrize(
    "question",
    [
        "2024 में अरब सागर से रिपोर्ट करने वाले तैरते यंत्रों की सूची",
        "2024 मध्ये अरबी समुद्रातून नोंदी पाठवणाऱ्या तरंगत्या उपकरणांची यादी",
    ],
)
def test_words_for_floats_are_not_places(index: PlaceIndex, question: str) -> None:
    assert scan(index, question).places == []
