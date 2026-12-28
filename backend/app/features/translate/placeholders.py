"""Hide figures and place names from the translator, and put them back.

The translator sees <ID1>, <ID2> and so on, the form IndicTrans2 learned to copy.
If one is lost, repeated, changed or moved past another, or a digit appears that we
did not put there, the translation is thrown away. Order matters because two
figures that swap places would each look right next to the wrong words.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

# A date, or a number with its unit, so the translator cannot move or reword either.
FIGURE = (
    r"(?:\d{4}-\d{2}-\d{2}"
    r"|(?:(?<![\w)])[-−])?\d+(?:[.,]\d+)*(?:\s?(?:%|°[CNE]|(?:crore litres|ham|dbar)\b))?)"
)
# The English to Indian model has no ">" in its vocabulary, so it writes <ID1 and
# sometimes a prime mark in its place. Only that closer may differ.
PLACEHOLDER = re.compile(r"<ID(\d+)[>′]?")


@dataclass(frozen=True)
class Masked:
    text: str
    values: list[str]  # values[0] belongs to <ID1>


def mask(text: str, names: Iterable[str] = ()) -> Masked:
    """Replace every name in `names` and every number."""
    longest_first = sorted(set(names), key=len, reverse=True)
    parts = [rf"(?<![^\W\d_]){re.escape(n)}(?![^\W\d_])" for n in longest_first]
    item = "(?:" + "|".join([*parts, FIGURE]) + ")"
    # "Raver (135.34%), Yawal (109.48%)" needs no translation and is hidden whole.
    entry = rf"{item} \({item}\)"
    pattern = rf"{entry}(?:, {entry})+|{item}"
    values: list[str] = []

    def hide(found: re.Match) -> str:
        values.append(found.group())
        return f"<ID{len(values)}>"

    return Masked(re.sub(pattern, hide, text), values)


def restore(translated: str, values: list[str]) -> str | None:
    """The values back in their places, or None if the translation is not safe."""
    found = [int(n) for n in PLACEHOLDER.findall(translated)]
    if found != list(range(1, len(values) + 1)):
        return None
    rest = PLACEHOLDER.sub("", translated)
    # isdigit() is true for Indian digits too, so an invented figure is caught.
    if any(letter.isdigit() or letter in "<>{}" for letter in rest):
        return None
    return PLACEHOLDER.sub(lambda m: values[int(m.group(1)) - 1], translated)
