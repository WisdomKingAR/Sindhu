"""Place names in Gujarati, Kannada and Malayalam questions, on the real alias list."""

from pathlib import Path

import pytest

from app.core import db
from app.core.scripts import from_devanagari, to_devanagari
from app.features.places.matcher import PlaceIndex
from app.features.places.native import with_english_names
from app.features.places.queries import load_aliases
from ingest import ingest_assessments


@pytest.fixture(scope="module")
def index(tmp_path_factory: pytest.TempPathFactory) -> PlaceIndex:
    database: Path = tmp_path_factory.mktemp("native") / "test.db"
    ingest_assessments.load(database)
    engine = db.make_engine(f"sqlite:///file:{database.as_posix()}?mode=ro&uri=true")
    with engine.connect() as connection:
        rows = load_aliases(connection)
    engine.dispose()
    return PlaceIndex(rows)


@pytest.mark.parametrize("language", ["gu", "kn", "ml"])
def test_scripts_move_to_devanagari_and_back(language: str) -> None:
    word = {"gu": "નાશિક", "kn": "ನಾಸಿಕ್", "ml": "നാസിക്"}[language]
    moved = to_devanagari(word, language)
    assert all("ऀ" <= c <= "ॿ" for c in moved)
    assert from_devanagari(moved, language) == word


@pytest.mark.parametrize(
    ("language", "question", "expected"),
    [
        ("gu", "નાશિક જિલ્લામાં ભૂગર્ભજળ?", "Nashik જિલ્લામાં ભૂગર્ભજળ?"),
        ("gu", "પુણેમાં ભૂગર્ભજળ", "Pune માં ભૂગર્ભજળ"),
        ("kn", "ಪುಣೆಯಲ್ಲಿ 2025ರ ಅಂತರ್ಜಲ", "Pune ಯಲ್ಲಿ 2025ರ ಅಂತರ್ಜಲ"),
        ("kn", "ಜಲಗಾಂವ್ ಜಿಲ್ಲೆಯ ತಾಲೂಕುಗಳು", "Jalgaon ಜಿಲ್ಲೆಯ ತಾಲೂಕುಗಳು"),
        ("ml", "ജൽഗാവ് ജില്ലയിലെ താലൂക്കുകൾ", "Jalgaon ജില്ലയിലെ താലൂക്കുകൾ"),
    ],
)
def test_only_the_place_name_changes(
    index: PlaceIndex, language: str, question: str, expected: str
) -> None:
    assert with_english_names(index, question, language) == expected


@pytest.mark.parametrize(
    ("language", "question"),
    [
        ("gu", "અમારા વિસ્તારમાં પાણી કેટલું સુરક્ષિત છે અને કેમ ઘટી રહ્યું છે?"),
        ("gu", "કયા તાલુકાઓ સૌથી વધુ પાણી વાપરે છે, મને યાદી બતાવો"),
        ("kn", "ನಮ್ಮ ಪ್ರದೇಶದಲ್ಲಿ ನೀರು ಎಷ್ಟು ಸುರಕ್ಷಿತವಾಗಿದೆ ಮತ್ತು ಏಕೆ ಕಡಿಮೆಯಾಗುತ್ತಿದೆ?"),
        ("ml", "ഞങ്ങളുടെ പ്രദേശത്തെ വെള്ളം എത്ര സുരക്ഷിതമാണ്, എന്തുകൊണ്ട് കുറയുന്നു?"),
        ("gu", "How safe is Nashik?"),
    ],
)
def test_ordinary_words_are_not_places(
    index: PlaceIndex, language: str, question: str
) -> None:
    assert with_english_names(index, question, language) is None
