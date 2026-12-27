"""Cut the place names out of a whole question. No model is used here.

At each word the longest known name wins, so "Mumbai Suburban" is not read as
"Mumbai". Case endings are taken off first (पुण्यात, nashikmadhe). The names found go
to matcher.py, which decides which stored place is meant or that we must ask.
"""

import re
import unicodedata
from dataclasses import dataclass

from app.core.schema import Place
from app.features.places.matcher import PlaceIndex, close_rows, key, match_place
from app.features.places.roman import is_devanagari

# Parts of words, so that forms such as तालुक्यात and talukyat match too.
UNIT_WORDS = re.compile(
    r"taluk|taluq|teh?sil|tah?a?sil|block|तालुक|तहसील|तहसिल|ब्लॉक|"
    r"તાલુક|ತಾಲ್ಲೂಕ|ತಾಲೂಕ|താലൂക്ക",
    re.IGNORECASE,
)
DISTRICT_WORDS = re.compile(
    r"district|jilh?[aey]|zill?a|जिल्ह|ज़िल|जिल|જિલ્લ|ಜಿಲ್ಲೆ|ജില്ല", re.IGNORECASE
)
# "Latur talukas" are the talukas inside Latur, so they do not make Latur a taluka.
PLURAL = re.compile(
    r"(taluk|taluq|tehsil|tahsil|block)\w*s$|taluke$|talukyan|तालुके|तालुकाओं|"
    r"तालुक्यां|तहसीलें|तहसीलों",
    re.IGNORECASE,
)

LONGEST_NAME = 4  # words


def _list(text: str) -> list[str]:
    """Word lists are written as plain text, with | between names of several words."""
    return text.split("|") if "|" in text else text.split()


SUFFIXES = {
    True: _list(  # Devanagari
        "मध्ये मधे मधील मधला मधली मधले मधल्या तील चा ची चे च्या चं त ला ने नी साठी हून "
        "वर बद्दल पेक्षा शी में का की के को से"
    ),
    False: _list(
        "madhe madhye madhale madhil madhla madhle madhli madhlya cha chi che chya "
        "atil til at t la ne sathi mein"
    ),
}
SUFFIXES = {k: sorted(v, key=len, reverse=True) for k, v in SUFFIXES.items()}

# Taluka names that are also everyday words. They count only next to "taluka" or
# with a capital letter inside a sentence, and so does any name of 4 letters or less.
EVERYDAY = {"nagar", "purna", "kannad", "kalyan"}
SHORT = 4

JOINING = {
    *_list("and or vs versus with than aur ani aani va ya और व या आणि किंवा से"),
}
# Words that stand before "taluka" or "district" without being a name.
NOT_NAMES = {
    *_list(
        "the a an this that which what whose each every any all one two three four "
        "five six seven eight nine ten same my our your other per in of by many how "
        "critical safe semi saline exploited over top worst best highest lowest first "
        "last most least entire whole"
    ),
    *_list(
        "kis kaun kaunsa kaunse konsa se sa kitne kitni kiti kuthla kuthlya kontya "
        "konta kute kuthe mere mera apne is us ek har sabhi sab mazya maza ya tya "
        "pratyek sarva ka ke ki cha che chi mein madhe"
    ),
    *_list(
        "किस कौन कौनसा कौनसे से सा सी कितने कितनी किन इस उस एक हर सभी सब मेरे मेरा अपने का के "
        "की में दो तीन चार पाँच पांच दस प्रत्येक सुरक्षित क्रिटिकल गंभीर दोहित अति अर्ध पूरे"
    ),
    *_list(
        "कोणत्या कोणता कोणते कोणत्याही कुठल्या कुठला किती माझ्या माझा या त्या आमच्या सर्व "
        "एका एक दहा पाच संपूर्ण शोषित इतर मध्ये"
    ),
}

# States and territories we hold nothing for. Cities are left to the model.
OTHER_STATES = {
    key(name)
    for name in _list(
        "Andhra Pradesh|Arunachal Pradesh|Assam|Bihar|Chhattisgarh|Goa|Gujarat|Haryana|"
        "Himachal Pradesh|Jharkhand|Karnataka|Kerala|Madhya Pradesh|Manipur|Meghalaya|"
        "Mizoram|Nagaland|Odisha|Orissa|Punjab|Rajasthan|Sikkim|Tamil Nadu|Tamilnadu|"
        "Telangana|Tripura|Uttar Pradesh|Uttarakhand|West Bengal|Delhi|Ladakh|Kashmir|"
        "Puducherry|Lakshadweep|Pakistan|Bangladesh|Nepal|Sri Lanka|"
        "आंध्र प्रदेश|अरुणाचल प्रदेश|असम|आसाम|बिहार|छत्तीसगढ़|छत्तीसगड|गोवा|गुजरात|हरियाणा|"
        "हिमाचल प्रदेश|झारखंड|कर्नाटक|केरल|केरळ|मध्य प्रदेश|मणिपुर|मेघालय|मिजोरम|नागालैंड|"
        "ओडिशा|पंजाब|राजस्थान|सिक्किम|तमिलनाडु|तामिळनाडू|तेलंगाना|तेलंगणा|त्रिपुरा|"
        "उत्तर प्रदेश|उत्तराखंड|पश्चिम बंगाल|दिल्ली|लद्दाख|कश्मीर|काश्मीर|पाकिस्तान"
    )
}


@dataclass(frozen=True)
class Word:
    text: str
    start: int
    end: int

    @property
    def key(self) -> str:
        return key(self.text)


@dataclass(frozen=True)
class Mention:
    place: Place
    first: int  # word numbers, last one included
    last: int


def split_words(text: str) -> list[Word]:
    """Runs of letters, vowel signs and digits. Python's \\w drops vowel signs."""
    words, start = [], None
    for at, letter in enumerate(f"{text} "):
        # Cf: the invisible joiners used in some Marathi spellings.
        inside = unicodedata.category(letter)[0] in "LMN" or (
            unicodedata.category(letter) == "Cf"
        )
        if inside and start is None:
            start = at
        elif not inside and start is not None:
            words.append(Word(text[start:at], start, at))
            start = None
    return words


def _stems(name: str) -> set[str]:
    """The forms a name takes before a case ending: पुणे becomes पुण्या."""
    forms = {name}
    if name[-1] in "ae":
        forms.add(f"{name[:-1]}ya")
    if name[-1] in "ाे":
        forms.add(f"{name[:-1]}्या")
        if name[-2:-1] == "र":
            forms.add(f"{name[:-2]}ऱ्या")
    if name[-2:-1] in ("ू", "ी"):  # लातूर becomes लातुरात
        short = {"ू": "ु", "ी": "ि"}[name[-2]]
        forms.add(f"{name[:-2]}{short}{name[-1]}")
    return {key(form) for form in forms}


OTHER_STATE_FORMS = {form for name in OTHER_STATES for form in _stems(name)}


def _without_ending(word: str) -> list[str]:
    """The word itself, then the word with each possible case ending removed."""
    found = [word]
    for suffix in SUFFIXES[is_devanagari(word)]:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            stem = word[: -len(suffix)]
            found.append(stem)
            if stem.endswith("ा"):
                found.append(stem[:-1])
    return found


class Scanner:
    """Finds the names in one question."""

    def __init__(self, index: PlaceIndex, question: str) -> None:
        self.index = index
        self.question = unicodedata.normalize("NFC", question)
        self.words = split_words(self.question)
        self.known: dict[str, str] = {}  # stem to a spelling the matcher knows
        for name, alias in index.rows:
            for stem in _stems(name):
                self.known.setdefault(stem, alias.alias)
        for name, alias in index.rows:  # a real spelling beats a derived form
            self.known[name] = alias.alias

    def mentions(self) -> list[Mention]:
        found, at = [], 0
        while at < len(self.words):
            for size in range(min(LONGEST_NAME, len(self.words) - at), 0, -1):
                place = self._read(at, at + size - 1)
                if place:
                    found.append(Mention(place, at, at + size - 1))
                    at += size
                    break
            else:
                at += 1
        return found

    def _word(self, at: int) -> str:
        return self.words[at].text if 0 <= at < len(self.words) else ""

    def _says_unit(self, at: int) -> bool:
        word = self._word(at)
        return bool(UNIT_WORDS.match(word)) and not PLURAL.search(word)

    def _says_district(self, at: int) -> bool:
        return bool(DISTRICT_WORDS.match(self._word(at)))

    def _read(self, first: int, last: int) -> Place | None:
        joined = "".join(word.key for word in self.words[first : last + 1])
        stems = _without_ending(joined)
        if OTHER_STATE_FORMS & set(stems):
            name = self.question[self.words[first].start : self.words[last].end]
            return Place(level="state", name=name[:100], state=name[:100])
        for stem in stems:
            if stem in self.known and self._is_meant(self.known[stem], first, last):
                return self._place(self.known[stem], last)
        for stem in stems:
            for level in ("district", "unit"):
                same = self.index.sounding(stem, level)
                if same and self._is_meant(same[0].alias, first, last):
                    return self._place(stem, last)
        return self._misspelt(joined, last) if first == last else None

    def _is_meant(self, name: str, first: int, last: int) -> bool:
        """Keep out names that are also ordinary words, such as Man, Pen and Bid."""
        letters = key(name)
        if self.index.exact(name, "state"):
            return True
        limit = SHORT if not self.index.exact(name, "district") else 3
        if is_devanagari(name) or (len(letters) > limit and letters not in EVERYDAY):
            return True
        beside = self._says_unit(last + 1) or self._says_unit(first - 1)
        beside = beside or self._says_district(last + 1)
        alone = len(self.words) == 1
        return beside or alone or (first > 0 and self._word(first)[0].isupper())

    def _misspelt(self, word: str, last: int) -> Place | None:
        """A long word one letter away from a name: Ratnagri. The matcher says so."""
        if is_devanagari(word) or word in NOT_NAMES:
            return None
        if close_rows(self.index, word, "district"):
            return self._place(word, last)
        if close_rows(self.index, word, "unit"):
            return self._place(word, last)
        return None

    def _place(self, name: str, last: int) -> Place:
        states = self.index.exact(name, "state")
        if states:
            state = states[0].canonical
            return Place(level="state", name=state, state=state)
        unit = self._says_unit(last + 1)
        return Place(level="unit" if unit else "district", name=name)

    def unknown(self, found: list[Mention]) -> list[Mention]:
        """A word that stands where a name should, as in "Foobar taluka"."""
        taken = {n for m in found for n in range(m.first, m.last + 1)}
        names = []
        for at in range(len(self.words) - 1):
            word = self._word(at)
            unit = self._says_unit(at + 1)
            if at in taken or not (unit or self._says_district(at + 1)):
                continue
            if key(word) in NOT_NAMES or len(key(word)) < 3 or key(word).isdigit():
                continue
            if UNIT_WORDS.match(word) or DISTRICT_WORDS.match(word):
                continue
            capital = word[0].isupper() and at > 0
            if capital or not found:
                place = Place(level="unit" if unit else "district", name=word[:100])
                names.append(Mention(place, at, at))
        return names

    def merge(self, found: list[Mention]) -> list[Place]:
        """Turn mentions into places.

        "Karjat, Raigad" is one taluka, but "Karjat and Raigad" are two places.
        The state is dropped from "Pune in Maharashtra" but kept when it is compared.
        """
        found = [m for n, m in enumerate(found) if not self._only_locates(found, n)]
        places: list[Place] = []
        at = 0
        while at < len(found):
            here = found[at]
            after = found[at + 1] if at + 1 < len(found) else None
            joined = after and self._as_one(here, after, len(found))
            places.append(joined or here.place)
            at += 2 if joined else 1
        return list({p.model_dump_json(): p for p in places}.values())

    def _listed(self, left: Mention, right: Mention, count: int) -> bool:
        """True for "A and B" or "A, B and C", false for "A, B" and "A in B"."""
        start, end = self.words[left.last].end, self.words[right.first].start
        between = self.question[start:end]
        words = {word.key for word in split_words(between)}
        return bool(words & JOINING or "&" in between or ("," in between and count > 2))

    def _only_locates(self, found: list[Mention], at: int) -> bool:
        """The held state beside another place, with nothing joining the two."""
        place = found[at].place
        if place.level != "state" or not self.index.exact(place.name, "state"):
            return False
        pairs = [found[n : n + 2] for n in (at - 1, at) if 0 <= n < len(found) - 1]
        return any(not self._listed(*pair, len(found)) for pair in pairs)

    def _as_one(self, left: Mention, right: Mention, count: int) -> Place | None:
        if self._listed(left, right, count):
            return None
        for unit, district in ((left, right), (right, left)):
            if "state" in (unit.place.level, district.place.level):
                return None
            if self._says_unit(district.last + 1):
                continue
            inside = Place(
                level="unit", name=unit.place.name, district=district.place.name
            )
            same = key(unit.place.name) == key(district.place.name)
            is_unit = unit.place.level == "unit" or not self.index.exact(
                unit.place.name, "district"
            )
            if is_unit and not same and match_place(self.index, inside).status == "ok":
                return inside
        return None


def find_places(index: PlaceIndex, question: str) -> list[Place]:
    """Every place the question names, in order. Names are still unmatched."""
    scanner = Scanner(index, question)
    found = scanner.mentions()
    found = sorted(found + scanner.unknown(found), key=lambda m: m.first)
    return scanner.merge(found)


def names_unit(index: PlaceIndex, place: Place) -> bool:
    """True for one taluka, False for a district or the state."""
    match = match_place(index, place)
    return bool(match.place) and match.place.level == "unit"
