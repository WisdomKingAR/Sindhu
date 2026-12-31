"""Order, limits on a figure, depth and sea figure, read from the question by code.

Everything here answers "did the user say this?". None means they did not, so a
follow-up can keep what the last question had.
"""

import re

from app.features.places.scan import DISTRICT_WORDS, UNIT_WORDS

I = re.IGNORECASE

# "Least safe" is the highest stage, so it is looked for before "least" and "safe".
_UNSAFE = re.compile(
    r"\bleast\s+safe\b|\bmost\s+unsafe\b|सब\s?से\s+(?:कम\s+सुरक्षित|असुरक्षित)|"
    r"सर्वात\s+(?:कमी\s+सुरक्षित|असुरक्षित)|\bsab\s?se\s+(?:kam\s+(?:safe|surakshit)|"
    r"asurakshit)|\bsarvat\s+(?:kami\s+(?:safe|surakshit)|asurakshit)",
    I,
)
# "At least 5" and "किमान 5" set a number of rows, not an order.
_LOWEST = re.compile(
    r"(?<!\bat )\bleast\b|\b(?:lowest|smallest|fewest|bottom|safest|minimum|minimal)\b|"
    r"\bmost\s+safe\b|सब\s?से\s+(?:कम|नीचे|सुरक्षित|निम्न)|निम्नतम|निम्न\s+स्तर|न्यूनतम|"
    r"सर्वात\s+(?:कमी|खाली|सुरक्षित)|कमीत\s+कमी|किमान(?!\s*\d)|"
    r"\bsab\s?se\s+(?:kam|neeche|safe|surakshit)\b|\bnyuntam\b|\bkimaan\b|"
    r"\bsarvat\s+(?:kami|safe|surakshit)\b|\bkamit\s+kami\b",
    I,
)
_HIGHEST = re.compile(
    r"\b(?:highest|most|maximum|largest|biggest|greatest|top)\b|"
    r"सब\s?से\s+(?:ज़्यादा|ज्यादा|अधिक|ऊपर)|सर्वाधिक|अधिकतम|कमाल|"
    r"सर्वात\s+(?:जास्त|अधिक|वर)|\bsab\s?se\s+(?:zyada|jyada|zyaada|adhik|upar)\b|"
    r"\bsarvat\s+(?:jast|jasta|adhik)\b|\bsarvadhik\b",
    I,
)
_WORST = re.compile(r"\bworst\b|सब\s?से\s+(?:खराब|ख़राब|बुरा|बुरे)|सर्वात\s+(?:वाईट|खराब)", I)
_BEST = re.compile(r"\bbest\b|सब\s?से\s+(?:अच्छ|बेहतर)|सर्वात\s+(?:चांगल|उत्तम)", I)
# For these more is better, so the worst place is the lowest one.
_MORE_IS_BETTER = {"recharge_ham", "extractable_ham", "left_ham"}


def lowest_first(question: str, metric: str | None = None) -> bool | None:
    if _UNSAFE.search(question):
        return False
    if _LOWEST.search(question):
        return True
    more_is_better = metric in _MORE_IS_BETTER
    if _WORST.search(question):
        return more_is_better
    if _BEST.search(question):
        return not more_is_better
    return False if _HIGHEST.search(question) else None


_CATEGORY = (
    r"(?:over[\s-]?exploited|semi[\s-]?critical|critical|safe|unsafe|stressed|"
    r"surakshit|gambhir|क्रिटिकल|गंभीर|सुरक्षित|असुरक्षित|अति[\s-]?दोहित|दोहित|"
    r"अर्ध[\s-]?गंभीर|शोषित|अतिशोषित|अंशतः)"
)
_SUPERLATIVE = re.compile(
    r"(?:\b(?:most|least)|सब\s?से(?:\s+(?:ज़्यादा|ज्यादा|अधिक|कम))?|"
    r"सर्वात(?:\s+(?:जास्त|अधिक|कमी))?|सर्वाधिक|"
    r"\bsab\s?se(?:\s+(?:zyada|jyada|adhik|kam))?|\bsarvat(?:\s+(?:jast|kami))?)\s+"
    + _CATEGORY,
    I,
)
_COUNT_RANK = re.compile(
    r"\b(?:most|fewest|least|(?:highest|largest|maximum)\s+number\s+of)\s+"
    + _CATEGORY
    + r"\s+(?:taluka|taluk|tehsil|tahsil|block)s\b",
    I,
)


def is_superlative(question: str) -> bool:
    """ "Most critical" is an order. It does not mean only the critical ones."""
    return bool(_SUPERLATIVE.search(question))


def ranks_by_count(question: str) -> bool:
    """ "The most critical talukas" of a district: a count, not a stage."""
    return bool(_COUNT_RANK.search(question))


_NUMBER = r"(\d+(?:[.,]\d+)*)"
_PERCENT = r"(?:%|per\s?cent\w*|pct\b|प्रतिशत|फ़ीसदी|फीसदी|टक्क[\u0900-\u097F]*|pratishat|takk\w*)"
_OVER = r"(?:above|over|more than|greater than|higher than|exceed\w*|beyond|crossed|>)"
_UNDER = r"(?:below|under|less than|lower than|fewer than|up to|at most|<)"
_THAN = r"(?:से|पेक्षा|च्या|se|peksha)?"
_MORE = r"(?:ज़्यादा|ज्यादा|अधिक|ऊपर|जास्त|वर|zyada|jyada|adhik|jast|upar)"
_LESS = r"(?:कम|नीचे|कमी|खाली|kam|kami|neeche)"
# What a number after "more than" may count instead: talukas, or a year.
_NOT_A_SHARE = re.compile(
    rf"\s*(?:(?:19|20)\d\d\b|\d+\s*(?:{UNIT_WORDS.pattern}|{DISTRICT_WORDS.pattern}|"
    r"years?|साल|वर्ष))",
    I,
)
_BETWEEN = re.compile(
    rf"{_NUMBER}\s*{_PERCENT}?\s*(?:-|–|to|and|से|ते|और|आणि|se|te)\s*{_NUMBER}\s*{_PERCENT}",
    I,
)
_LIMITS = (
    ("over", re.compile(rf"{_OVER}\s*(?={_NUMBER})", I)),
    ("under", re.compile(rf"{_UNDER}\s*(?={_NUMBER})", I)),
    ("over", re.compile(rf"{_NUMBER}\s*{_PERCENT}\s*{_THAN}\s*{_MORE}", I)),
    ("under", re.compile(rf"{_NUMBER}\s*{_PERCENT}\s*{_THAN}\s*{_LESS}", I)),
)
_VOLUME = re.compile(r"\bham\b|hectare|\bbcm\b|\bmcm\b|हेक्टेयर|हेक्टर", I)
_IN_WORDS = re.compile(rf"(?:{_OVER}|{_UNDER})\s+[a-z]+\s+{_PERCENT}", I)
_AT_LEAST = re.compile(rf"\bat least\s+{_NUMBER}\s*{_PERCENT}", I)
# docs/02 section 7. Only these limits are exactly one category.
_CATEGORY_OF = {
    ("over", 100): "over_exploited",
    ("under", 70): "safe",
    (70, 90): "semi_critical",
    (90, 100): "critical",
}
UNSUPPORTED = "unsupported"


def share_limit(question: str) -> str | None:
    """The category a limit such as "above 100%" means, or UNSUPPORTED, or None."""
    if both := _BETWEEN.search(question):
        low, high = (float(part.replace(",", "")) for part in both.groups())
        return _CATEGORY_OF.get((low, high), UNSUPPORTED)
    for side, pattern in _LIMITS:
        found = pattern.search(question)
        if not found:
            continue
        if _NOT_A_SHARE.match(question, found.end()):
            continue
        if _VOLUME.search(question):
            return UNSUPPORTED
        number = float(found.group(1).replace(",", ""))
        return _CATEGORY_OF.get((side, number), UNSUPPORTED)
    if _IN_WORDS.search(question) or _AT_LEAST.search(question):
        return UNSUPPORTED
    return None


_DEPTH = re.compile(
    r"(\d+)\s*(?:m\b|met(?:re|er)s?\b|dbar\b|decibars?\b|मीटर|मी\b|डेसिबार)", I
)


def depths(question: str) -> list[int]:
    """Depths asked for. A metre is read as a decibar (docs/02 section 7)."""
    return sorted({int(number) for number in _DEPTH.findall(question)})


def without_depths(question: str) -> str:
    """ "2000 m" is a depth, not the year 2000."""
    return _DEPTH.sub(" ", question)


_SEA_FIGURES = {
    "psal": re.compile(
        r"salin|salt|लवणता|क्षार|नमक|खार|\bnamak|\bkshar|\blavanta|\bkhara", I
    ),
    "temp_c": re.compile(
        r"temperature|\btemp\b|warm|\bhot|\bcold|\bheat|तापमान|गरम|गर्म|ठंड|थंड|"
        r"\btaa?pman|\bgaram|\bthand",
        I,
    ),
}
_SEA = re.compile(r"\bsea\b|\bocean|\bargo\b|\bfloats?\b|समुद्र|सागर|आर्गो|\bsamudr", I)
# Saline is also a groundwater category.
_SALINE = re.compile(r"\bsaline\b|खार[ाीे]|लवणीय|क्षारयुक्त|क्षारीय", I)
_LAND = re.compile(
    r"groundwater|recharge|extraction|exploited|critical|भूजल|पुनर्भरण|दोहन|उपसा|उपशा|"
    rf"\bbhujal|{UNIT_WORDS.pattern}|{DISTRICT_WORDS.pattern}",
    I,
)


def sea_figure(question: str) -> str | None:
    """Temperature or salinity, when exactly one of them is named."""
    named = [name for name, words in _SEA_FIGURES.items() if words.search(question)]
    return named[0] if len(named) == 1 else None


def names_other_data(question: str, ocean: bool) -> bool:
    """True when the words are plainly about the sea after a question on land, or
    the other way round."""
    figure = sea_figure(question if ocean else _SALINE.sub(" ", question))
    sea = bool(_SEA.search(question)) or bool(figure)
    land = bool(_LAND.search(question))
    return land and not sea if ocean else sea and not land


# Words that ask for another kind of answer. A follow-up cannot change that.
_KINDS = {
    "trend": re.compile(
        r"\btrend|over the years|over time|year by year|रुझान|ट्रेंड|साल दर साल|"
        r"वर्षानुसार",
        I,
    ),
    "sector_split": re.compile(
        r"irrigation|farming|industr|domestic|household|सिंचाई|सिंचन|शेती|खेती|उद्योग|"
        r"घरेलू|घरगुती|\bsheti|\bkheti|\budyog",
        I,
    ),
    "category_count": re.compile(
        r"how many|number of|कितने\s+(?:तालुक|जिल|ज़िल)|किती\s+(?:तालुक|जिल्ह)|"
        r"\bkitne\s+(?:taluk|jil|zil)|\bkiti\s+(?:taluk|jil)",
        I,
    ),
}


def kind_named(question: str) -> str | None:
    return next((k for k, words in _KINDS.items() if words.search(question)), None)
