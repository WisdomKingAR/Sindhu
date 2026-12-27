"""Place names in a Gujarati, Kannada or Malayalam question.

The place scan reads Latin and Devanagari (so Konkani). Here each word is moved to Devanagari,
compared by sound with the spellings we hold, and replaced by the English name, so
the rest of the steps can read it. Only the name changes: the sentence is not
translated. A name counts when nothing or a known case ending follows it.

The endings were written with an AI tool and no speaker has checked them. A missing
one only means the place is not found.
"""

import re

from app.core.scripts import to_devanagari
from app.features.places.matcher import PlaceIndex, key
from app.features.places.roman import sound
from app.features.places.scan import DISTRICT_WORDS, UNIT_WORDS, Word, split_words

ENDINGS = {
    "gu": "માંથી માંના માંની માં ના ની નું નો ને થી",
    "kn": ("ನಲ್ಲಿರುವ ದಲ್ಲಿರುವ ಯಲ್ಲಿರುವ ನಲ್ಲಿನ ದಲ್ಲಿನ ಯಲ್ಲಿನ ನಲ್ಲಿ ದಲ್ಲಿ ಯಲ್ಲಿ ಲ್ಲಿ ಿನ ನ ದ"),
    "ml": "യിലുള്ള യിലെ യിൽ ിലുള്ള ിലെ ിൽ യുടെ ിന്റെ ന്റെ ലെ ൽ",
}
ENDINGS = {
    lang: sorted(words.split(), key=len, reverse=True)
    for lang, words in ENDINGS.items()
}
# Kannada and Malayalam have short e and o, which our place spellings do not use.
SHORT_VOWELS = str.maketrans("\u090e\u0912\u0946\u094a", "\u090f\u0913\u0947\u094b")
INVISIBLE = re.compile("[\u200b-\u200d]")
# A shorter sound could as well be an ordinary word.
MIN_SOUND = 4


def _held(index: PlaceIndex, word: str, before_unit_word: bool) -> set[str]:
    """The stored names this Devanagari word can be."""
    if len(key(word)) < 3:
        return set()
    long_enough = before_unit_word or len(sound(word)) >= MIN_SOUND
    for level in ("district", "unit", "state"):
        rows = index.exact(word, level)
        if not rows and level != "state" and long_enough:
            rows = index.sounding(word, level)
        if rows:
            return {row.canonical for row in rows}
    return set()


def _read(
    index: PlaceIndex, word: Word, language: str, before_unit_word: bool
) -> tuple[int, set[str]] | None:
    """(length of the name inside the word, the names it can be)."""
    for ending in ["", *ENDINGS[language]]:
        if not word.text.endswith(ending):
            continue
        stem = word.text[: len(word.text) - len(ending)]
        plain = to_devanagari(INVISIBLE.sub("", stem), language)
        found = _held(index, plain.translate(SHORT_VOWELS), before_unit_word)
        if found:
            return len(stem.rstrip("\u200b\u200c\u200d")), found
    return None


def with_english_names(index: PlaceIndex, question: str, language: str) -> str | None:
    """The question with each place we hold written in English.

    None when no place was found, or when a word could be either of two places:
    choosing one would give a right-looking answer for the wrong place.
    """
    words = split_words(question)
    found = []
    for at, word in enumerate(words):
        if word.text.isascii():
            continue  # the scan already reads these
        if DISTRICT_WORDS.match(word.text) or UNIT_WORDS.match(word.text):
            continue
        after = words[at + 1].text if at + 1 < len(words) else ""
        kind = bool(DISTRICT_WORDS.match(after) or UNIT_WORDS.match(after))
        if read := _read(index, word, language, kind):
            length, names = read
            if len(names) != 1:
                return None
            found.append((word.start, word.start + length, names.pop()))
    for start, end, name in reversed(found):
        # A case ending stuck to the name is kept as its own word.
        gap = " " if end < len(question) and not question[end].isspace() else ""
        question = f"{question[:start]}{name}{gap}{question[end:]}"
    return question if found else None
