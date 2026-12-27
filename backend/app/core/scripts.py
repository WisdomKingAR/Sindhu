"""Move text between Devanagari and the Gujarati, Kannada and Malayalam scripts.

Unicode lays the four blocks out in the same order, so a letter is moved by adding
a fixed distance. Place matching reads Devanagari, and IndicTrans2 writes these
languages in it.
"""

import unicodedata

DEVANAGARI = 0x0900
BLOCKS = {"gu": 0x0A80, "kn": 0x0C80, "ml": 0x0D00}
SHARED = {0x0964, 0x0965}  # the danda is used by all of them
# Malayalam writes some final consonants as single letters with no Devanagari twin.
CHILLU = str.maketrans(
    {
        "\u0d7a": "\u0923\u094d",
        "\u0d7b": "\u0928\u094d",
        "\u0d7c": "\u0930\u094d",
        "\u0d7d": "\u0932\u094d",
        "\u0d7e": "\u0933\u094d",
        "\u0d7f": "\u0915\u094d",
    }
)


def _shift(letter: str, source: int, target: int) -> str:
    offset = ord(letter) - source
    if not 0 <= offset < 0x80 or ord(letter) in SHARED:
        return letter
    moved = chr(target + offset)
    # A gap in the target block: keep the letter rather than write an unused code.
    return moved if unicodedata.name(moved, "") else letter


def to_devanagari(text: str, language: str) -> str:
    """Other languages are returned unchanged."""
    block = BLOCKS.get(language)
    if block is None:
        return text
    if language == "ml":
        text = text.translate(CHILLU)
    return "".join(_shift(letter, block, DEVANAGARI) for letter in text)


def from_devanagari(text: str, language: str) -> str:
    block = BLOCKS.get(language)
    if block is None:
        return text
    return "".join(_shift(letter, DEVANAGARI, block) for letter in text)
