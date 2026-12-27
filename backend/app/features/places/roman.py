"""Write a Devanagari name in Latin letters, and compare names by sound.

Only district names have Devanagari spellings in the alias table. A taluka such as
फलटण is matched by writing it as "phaltan" first. This is a simple letter map,
not a language model, so a name whose English spelling is irregular (जावळी is Jaoli
in the report) is not found, and the user is asked.
"""

import re
import unicodedata


def _table(letters: str, sounds: str) -> dict[str, str]:
    """Pair each Devanagari letter with its sound."""
    return dict(zip(letters, sounds.split(), strict=True))


CONSONANTS = (
    _table("कखगघङ", "k kh g gh n")
    | _table("चछजझञ", "ch ch j jh n")
    | _table("टठडढण", "t th d dh n")
    | _table("तथदधन", "t th d dh n")
    | _table("पफबभम", "p ph b bh m")
    | _table("यरलळवशषसह", "y r l l v sh sh s h")
)
VOWELS = _table("अआइईउऊऋएऐओऔऑॲ", "a a i i u u ru e ai o au o a")
SIGNS = _table("ािीुूृेैोौॉॅ", "a i i u u ru e ai o au o a")
VIRAMA = "्"
NASALS = "ंँ"
LIPS = ("p", "b", "m")
HIDDEN = "ə"  # the "a" after a bare consonant, which is often not spoken

# Pairs that are one sound in place names. Applied to both sides of a comparison.
SAME_SOUND = (
    ("w", "v"),
    ("z", "j"),
    ("aa", "a"),
    ("ee", "i"),
    ("oo", "u"),
    ("chh", "ch"),
    ("gaon", "gav"),
    ("ganv", "gav"),
    ("iya", "ia"),
)


# An "a" between two short syllables may or may not be written: Baramati, baramti.
CONSONANT = "(?:[kgcjtdpbs]h|[b-df-hj-np-tv-z])"
SILENT_A = re.compile(f"(.*[aeiou]{CONSONANT})a({CONSONANT}[aeiou])")


def is_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text))


def roman(text: str) -> str:
    """फलटण gives phaltan. Other scripts are returned unchanged, in lower case."""
    # NFD splits ऱ and ड़ into a letter and a dot. The dot is then ignored.
    letters = [c for c in unicodedata.normalize("NFD", text.casefold()) if c != "़"]
    sounds: list[str] = []
    for place, letter in enumerate(letters):
        if letter in CONSONANTS:
            sounds += [CONSONANTS[letter], HIDDEN]
        elif letter in SIGNS or letter == VIRAMA:
            if sounds and sounds[-1] == HIDDEN:
                sounds.pop()
            if letter in SIGNS:
                sounds.append(SIGNS[letter])
        elif letter in NASALS:
            after = "".join(letters[place + 1 : place + 2])
            # Capitals until the end: ं belongs to the vowel before it.
            sounds.append("M" if CONSONANTS.get(after, "")[:1] in LIPS else "N")
        else:
            sounds.append(VOWELS.get(letter, letter))
    return "".join(_drop_hidden(sounds)).replace(HIDDEN, "a").lower()


def _drop_hidden(sounds: list[str]) -> list[str]:
    """Leave out the "a" nobody says: फलटण is phaltan, not phalatana."""
    kept = list(sounds)
    if len(kept) > 2 and kept[-1] == HIDDEN:
        kept.pop()
    vowels = {HIDDEN, *VOWELS.values()}
    # From the end: vowel, consonant, a, consonant, vowel loses its middle "a".
    for at in range(len(kept) - 3, 1, -1):
        if kept[at] != HIDDEN or at + 2 >= len(kept):
            continue
        before, left, right, after = (
            kept[at - 2],
            kept[at - 1],
            kept[at + 1],
            kept[at + 2],
        )
        if (
            before in vowels | {"M", "N"}
            and after in vowels
            and not {left, right} & vowels
        ):
            del kept[at]
    return kept


def sound(name: str) -> str:
    """A key that is equal for spellings of one sound: Malegaon and मालेगाव."""
    letters = "".join(c for c in roman(name) if c.isalnum())
    for old, new in SAME_SOUND:
        letters = letters.replace(old, new)
    # Greedy, so the last one goes first and each pass drops one.
    while (shorter := SILENT_A.sub(r"\1\2", letters, count=1)) != letters:
        letters = shorter
    return re.sub(r"(.)\1+", r"\1", letters)
