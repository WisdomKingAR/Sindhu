"""Match a typed place name to one place in the database, or say why we cannot.

Order: exact spelling, then (for Devanagari) the same sound, then a very close
spelling, then give up and offer names.
A wrong place gives a correct-looking wrong answer, so doubt always means asking.
"""

import unicodedata
from dataclasses import dataclass, field
from functools import cached_property
from typing import Literal

from rapidfuzz import fuzz

from app.core.schema import Place
from app.features.places.queries import Alias
from app.features.places.roman import is_devanagari, roman, sound

# Chosen on 27 Dec 2026 from the Maharashtra alias list. Real misspellings scored
# 90 to 96. Short names are left out because one letter can be another town:
# Vashi scores 91 against Vashim (Washim).
CLOSE_SCORE = 90
CLOSE_MIN_LETTERS = 6
CLOSE_LEAD = 10  # the best place must beat the next place by this much
SUGGEST_SCORE = 50
SUGGEST_COUNT = 3


@dataclass(frozen=True)
class Match:
    status: Literal["ok", "ambiguous", "unknown", "outside"]
    place: Place | None = None
    options: list[Place] = field(default_factory=list)
    guessed: bool = False  # matched by sound or a close spelling, not an exact one
    also_unit: bool = False  # a district whose name is also a taluka


def key(name: str) -> str:
    """Compare names without case, spaces or punctuation, in any script."""
    # NFC gives one form to letters such as ढ़ that can be typed in two ways.
    # Vowel signs are marks (M), so str.isalnum() would wrongly drop them.
    letters = unicodedata.normalize("NFC", name).casefold()
    return "".join(c for c in letters if unicodedata.category(c)[0] in "LMN")


def to_place(row: Alias) -> Place:
    return Place(
        level=row.level,
        name=row.canonical,
        state=row.state,
        district=row.district if row.level == "unit" else None,
    )


def unique_places(rows: list[Alias]) -> list[Place]:
    """Several spellings of one place count once."""
    places = {(r.level, r.state, r.district, r.canonical): to_place(r) for r in rows}
    return [places[k] for k in sorted(places)]


class PlaceIndex:
    """All spellings in memory. Built once from the place_alias table."""

    def __init__(self, aliases: list[Alias]) -> None:
        self.rows = [(key(a.alias), a) for a in aliases]

    def exact(self, name: str, level: str) -> list[Alias]:
        wanted = key(name)
        return [a for k, a in self.rows if k == wanted and a.level == level]

    @cached_property
    def sounds(self) -> dict[str, list[Alias]]:
        """Latin spellings by sound. Worked out only when a question needs it."""
        found: dict[str, list[Alias]] = {}
        for k, a in self.rows:
            if not is_devanagari(k):
                found.setdefault(sound(k), []).append(a)
        return found

    def sounding(self, name: str, level: str) -> list[Alias]:
        """Every place that sounds like a Devanagari name: Selu and Seloo are both
        सेलू, so both come back and the user is asked."""
        if not is_devanagari(name):
            return []
        return [a for a in self.sounds.get(sound(name), []) if a.level == level]

    def headquarters(self, name: str) -> list[Alias]:
        """The taluka named after its district, when the report spells it differently.

        The report has Nashik district but Nasik taluka. Every spelling of the
        district is tried on the talukas inside that district.
        """
        found = []
        for district in self.exact(name, "district"):
            spellings = {
                k
                for k, a in self.rows
                if a.level == "district" and a.canonical == district.canonical
            }
            found += [
                a
                for k, a in self.rows
                if a.level == "unit"
                and a.district == district.canonical
                and k in spellings
            ]
        return found

    def ranked(self, name: str, levels: tuple[str, ...]) -> list[tuple[float, Alias]]:
        """Best score for each place, highest first."""
        wanted = key(name)
        best: dict[tuple, tuple[float, Alias]] = {}
        for k, a in self.rows:
            if a.level not in levels:
                continue
            score = fuzz.ratio(wanted, k)
            place = (a.level, a.state, a.district, a.canonical)
            if place not in best or score > best[place][0]:
                best[place] = (score, a)
        return sorted(best.values(), key=lambda item: -item[0])


def close_rows(index: PlaceIndex, name: str, level: str) -> list[Alias]:
    """The one place spelled almost like `name`, or nothing if there is doubt."""
    # Sound has been tried for Devanagari. A guess on top of our own Latin spelling
    # goes too far: इंदौर (Indore) came out as Indapur.
    if is_devanagari(name) or len(key(name)) < CLOSE_MIN_LETTERS:
        return []
    ranked = index.ranked(name, (level,))
    if not ranked or ranked[0][0] < CLOSE_SCORE:
        return []
    best = ranked[0][1]
    # Two talukas with the same name are not rivals here: both are returned, and
    # the caller then asks which one.
    rivals = [s for s, a in ranked if a.canonical != best.canonical]
    if rivals and ranked[0][0] - rivals[0] < CLOSE_LEAD:
        return []
    return [a for _, a in ranked if a.canonical == best.canonical]


def suggest(index: PlaceIndex, name: str, levels: tuple[str, ...]) -> list[Place]:
    """Up to three names to offer, longer forms first: Nagpur gives Nagpur Rural."""
    name = roman(name) if is_devanagari(name) else name
    wanted = key(name)
    ranked = [(s, a) for s, a in index.ranked(name, levels) if s >= SUGGEST_SCORE]
    ranked.sort(key=lambda item: not key(item[1].alias).startswith(wanted))
    return [to_place(a) for _, a in ranked[:SUGGEST_COUNT]]


def match_place(index: PlaceIndex, place: Place, said_unit: bool = True) -> Match:
    """Match one place. `said_unit`: the user wrote taluka, tehsil or block."""
    state = place.name if place.level == "state" else place.state
    states = index.exact(state, "state") if state else []
    if state and not states:
        return Match("outside")
    if place.level == "state":
        return Match("ok", to_place(states[0]))

    level = place.level
    bare = level == "unit" and not said_unit
    own_district = not place.district or key(place.district) == key(place.name)
    if bare and own_district and index.exact(place.name, "district"):
        level = "district"

    rows, guessed = _find(index, place.name, level)
    if states:
        rows = [r for r in rows if r.state == states[0].state]
    options = unique_places(rows)
    if not options:
        levels = ("unit",) if level == "unit" else ("district", "unit")
        return Match("unknown", options=suggest(index, place.name, levels))

    if place.district and options[0].level == "unit":
        named = {r.canonical for r in index.exact(place.district, "district")}
        inside = [p for p in options if p.district in named]
        if len(inside) != 1:  # the taluka is not in that district: ask
            return Match("ambiguous", options=options)
        options = inside
    if len(options) > 1:
        return Match("ambiguous", options=options)

    found = options[0]
    also_unit = found.level == "district" and bool(
        index.exact(place.name, "unit") or index.headquarters(place.name)
    )
    return Match("ok", found, guessed=guessed, also_unit=also_unit)


def _find(index: PlaceIndex, name: str, level: str) -> tuple[list[Alias], bool]:
    """Rows for a name and whether the spelling had to be guessed."""
    if level == "unit":
        rows = index.exact(name, "unit") or index.headquarters(name)
        if rows or index.exact(name, "district"):
            # A district with no taluka of that name (Nagpur) is not swapped in.
            return rows, False
        return index.sounding(name, "unit") or close_rows(index, name, "unit"), True
    rows = index.exact(name, "district") or index.exact(name, "unit")
    if rows:
        return rows, False
    rows = index.sounding(name, "district") or index.sounding(name, "unit")
    rows = rows or close_rows(index, name, "district")
    return rows or close_rows(index, name, "unit"), True
