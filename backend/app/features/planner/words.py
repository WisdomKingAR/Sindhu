"""Years, months, limits and script, read from the question by code.

The decision model only picks from fixed choices, so every figure in a plan comes
from here. int() reads Devanagari and other Indian digits as they are.
"""

import calendar
import datetime
import re

from app.features.places.matcher import key
from app.features.places.scan import split_words

DEFAULT_LIMIT = 20
MAX_LIMIT = 100

YEAR = re.compile(r"(?<!\d)(\d{4})(?:\s*[-–/]\s*(\d{2})(?!\d))?(?!\d)")
# "2023 to 2025", "2023 से 2025", "2023 ते 2025", "2023-2025"
RANGE = re.compile(
    r"\d{4}\s*(?:[-–]|to|till|until|through|se|te|से|ते|पासून)\s*\d{4}(?!\d)",
    re.IGNORECASE,
)
SINCE = re.compile(
    r"\bsince\b|\bfrom\b|\bonwards?\b|पासून|\d\s*से\b|के बाद|\bpasun\b", re.IGNORECASE
)

# Forms start with these. A case ending may follow (डिसेंबरमध्ये).
MONTHS = [
    ("january", "jan", "janevari", "जनवरी", "जानेवारी"),
    ("february", "feb", "farvari", "फरवरी", "फ़रवरी", "फेब्रुवारी"),
    ("march", "mar", "मार्च"),
    ("april", "apr", "एप्रिल", "अप्रैल"),
    ("may", "mai", "मई", "मे"),
    ("june", "jun", "जून"),
    ("july", "jul", "julai", "जुलाई", "जुलै"),
    ("august", "aug", "अगस्त", "ऑगस्ट"),
    ("september", "sep", "sept", "सितंबर", "सितम्बर", "सप्टेंबर"),
    ("october", "oct", "अक्टूबर", "अक्तूबर", "ऑक्टोबर"),
    ("november", "nov", "नवंबर", "नवम्बर", "नोव्हेंबर"),
    ("december", "dec", "disambar", "दिसंबर", "दिसम्बर", "डिसेंबर"),
]
MONTH_OF = {key(name): n for n, names in enumerate(MONTHS, 1) for name in names}
# "may", "mar" and मे are also ordinary words, so these need a year beside them.
DOUBTFUL = {"may", "mai", "mar", "मे"}
MONTH_ENDINGS = ("मध्ये", "मधील", "महिन्यात", "पासून", "पर्यंत", "ात", "त")

NUMBERS = {
    key(word): number
    for number, forms in {
        2: "two दो दोन",
        3: "three तीन teen",
        4: "four चार char",
        5: "five पाँच पांच पाच paanch panch pach",
        6: "six छह सहा",
        7: "seven सात saat",
        8: "eight आठ aath",
        9: "nine नौ नऊ",
        10: "ten दस दहा das daha",
        15: "fifteen पंद्रह पंधरा",
        20: "twenty बीस वीस",
    }.items()
    for word in forms.split()
}

SCRIPTS = {
    "gu": re.compile(r"[\u0A80-\u0AFF]"),
    "kn": re.compile(r"[\u0C80-\u0CFF]"),
    "ml": re.compile(r"[\u0D00-\u0D7F]"),
}


def script_language(question: str) -> str | None:
    """A language that has a script of its own. Devanagari and Latin are shared."""
    return next((lang for lang, s in SCRIPTS.items() if s.search(question)), None)


def years(question: str) -> list[int]:
    """Every year written in the question. "2023-24" gives both."""
    found = set()
    for whole, short in YEAR.findall(question):
        year = int(whole)
        if not 1900 <= year <= 2100:
            continue
        found.add(year)
        if short and int(short) == (year + 1) % 100:
            found.add(year + 1)
    return sorted(found)


def trend_years(question: str, held: tuple[int, ...]) -> list[int]:
    """The years a trend covers: a range is filled in, and no year means all."""
    named = years(question)
    if not named:
        return list(held)
    if len(named) == 1 and SINCE.search(question) and named[0] <= held[-1]:
        return list(range(named[0], held[-1] + 1))
    if len(named) == 2 and RANGE.search(question):
        return list(range(named[0], named[1] + 1))
    return named


def _month(word: str) -> int | None:
    if word in MONTH_OF:
        return MONTH_OF[word]
    for ending in MONTH_ENDINGS:
        stem = word.removesuffix(key(ending))
        if stem != word and stem not in DOUBTFUL and stem in MONTH_OF:
            return MONTH_OF[stem]
    return None


def _months(question: str) -> list[tuple[int, int | None]]:
    """(month, year written just after or before it) in the order typed."""
    keys = [key(word.text) for word in split_words(question)]

    def year_at(at: int) -> int | None:
        named = years(keys[at][:4]) if 0 <= at < len(keys) else []
        return named[0] if named else None

    found = []
    for at, word in enumerate(keys):
        month = _month(word)
        year = year_at(at + 1) or year_at(at - 1)
        if month and (year or word not in DOUBTFUL):
            found.append((month, year_at(at + 1) or year))
    return found


def ocean_dates(
    question: str, latest: int
) -> tuple[datetime.date, datetime.date] | None:
    """First and last day asked about. A month without a year is in `latest`.

    None when no date is named, or when years with a gap are (the years are enough).
    """
    named = years(question)
    months = _months(question)
    if not months:
        if not named or named[-1] - named[0] >= len(named):
            return None
        return datetime.date(named[0], 1, 1), datetime.date(named[-1], 12, 31)
    default = named[-1] if named else latest
    (first, first_year), (last, last_year) = months[0], months[-1]
    last_year = last_year or default
    first_year = first_year or last_year
    start = datetime.date(first_year, first, 1)
    end = datetime.date(last_year, last, calendar.monthrange(last_year, last)[1])
    return (start, end) if start <= end else None


def limit(question: str) -> int:
    """How many rows were asked for, as in "top 5" or "दहा जिल्हे"."""
    for word in split_words(question):
        name = key(word.text)
        number = int(name) if name.isdecimal() else NUMBERS.get(name)
        if number and 2 <= number <= MAX_LIMIT:
            return number
    return DEFAULT_LIMIT
