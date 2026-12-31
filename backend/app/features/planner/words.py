"""Years, months, limits and script, read from the question by code.

The decision model only picks from fixed choices, so every figure in a plan comes
from here. int() reads Devanagari and other Indian digits as they are.
"""

import calendar
import datetime
import re

from app.features.places.matcher import key
from app.features.places.scan import DISTRICT_WORDS, UNIT_WORDS, Found, split_words
from app.features.places.vocabulary import word_list
from app.features.planner import filters

DEFAULT_LIMIT = 20
MAX_LIMIT = 100

# The districts on the sea, for "talukas near the Arabian Sea". Mumbai is left out:
# it has no taluka assessment.
COASTAL = ("Palghar", "Thane", "Raigad", "Ratnagiri", "Sindhudurg")
_COAST = re.compile(
    r"\b(?:coast(?:al)?|konkan|sea\s?shore|arabian\s+sea)\b|\b(?:near|by)\s+(?:the\s+)?sea\b|"
    r"तटीय|समुद्र|किनार|कोकण|कोंकण",
    re.IGNORECASE,
)


def near_coast(question: str) -> bool:
    return bool(_COAST.search(question))

YEAR = re.compile(r"(?<!\d)(\d{4})(?:\s*[-–/]\s*(\d{2})(?!\d))?(?!\d)")
# "2023 to 2025", "2023 से 2025", "2023 ते 2025", "2023-2025"
RANGE = re.compile(
    r"\d{4}\s*(?:[-–]|to|till|until|through|se|te|से|ते|पासून)\s*\d{4}(?!\d)",
    re.IGNORECASE,
)
SINCE = re.compile(
    r"\bsince\b|\bfrom\s+(?:the\s+)?\d{4}|\bonwards?\b|पासून|के बाद|\bpasun\b|"
    # Not \b: Python does not count a vowel sign as part of a word.
    r"\d\s*से(?=\s|$)(?!\s*(?:ज़्यादा|ज्यादा|अधिक|कम|तुलना))",
    re.IGNORECASE,
)
# "The last 2 years", "पिछले 3 साल"
RECENT = re.compile(
    r"(?:last|past|previous|recent|पिछले|गेल्या|मागील|pichh?le|gelya)\s+(\S+)\s+"
    r"(?:years?|साल|वर्ष|saal|varsh)",
    re.IGNORECASE,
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

# Words just before a number of rows.
LEADS = {
    key(word)
    for word in word_list(
        "top first highest lowest worst best bottom largest smallest safest least most "
        "टॉप शीर्ष पहले पहिले पहिल्या सर्वोच्च अव्वल pehle pahile pahle"
    )
}
# "5 most stressed talukas" is a number of rows, "5 in all talukas" is not.
BREAKS = {
    key(word)
    for word in word_list(
        "in at by for with and or which what is are में मे और या मध्ये आणि किंवा कौन कोणते "
        "mein aur ani"
    )
}
GIVE = {key(word) for word in word_list("बता दिखा दे लिख बना कर भेज सुना समझा निकाल")}
NOT_ROWS = re.compile(
    r"\s*(?:%|per\s?cent|pct\b|प्रतिशत|फ़ीसदी|फीसदी|टक्क|pratishat|takk|years?\b|saal|varsh|"
    r"साल|वर्ष|months?\b|महीन|महिन|m\b|met(?:re|er)|मीटर|dbar)",
    re.IGNORECASE,
)

SCRIPTS = {
    "gu": re.compile(r"[\u0A80-\u0AFF]"),
    "kn": re.compile(r"[\u0C80-\u0CFF]"),
    "ml": re.compile(r"[\u0D00-\u0D7F]"),
}


# Speech to text writes a year as words ("दो हज़ार पच्चीस"). Entry n is the word for n + 1.
_HINDI = (
    "एक दो तीन चार पांच|पाँच छह|छः सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह|पन्द्रह सोलह सत्रह अठारह "
    "उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस"
)
_MARATHI = (
    "एक दोन तीन चार पाच सहा सात आठ नऊ दहा अकरा बारा तेरा चौदा पंधरा सोळा सतरा अठरा "
    "एकोणीस वीस एकवीस बावीस तेवीस चोवीस पंचवीस सव्वीस सत्तावीस अठ्ठावीस एकोणतीस तीस"
)
SPOKEN_NUMBERS = {
    spelling: number
    for words in (_HINDI, _MARATHI)
    for number, word in enumerate(words.split(), 1)
    for spelling in word.split("|")
}
SPOKEN_YEAR = re.compile(
    r"(?:दो|दोन)\s+(?:हज\u093c?ार|ह\u095bार)\s+("
    + "|".join(sorted(SPOKEN_NUMBERS, key=len, reverse=True))
    # The word must end here (Marathi may glue "मध्ये" on), and "पाँच सौ" is not a year.
    + r")(?=मध्ये|च्या|साली|(?![\u0900-\u0963]))(?!\s+(?:सौ|शे))"
)


def spoken_years(text: str) -> str:
    """The same text with a year said in Hindi or Marathi words written in digits."""
    return SPOKEN_YEAR.sub(lambda said: str(2000 + SPOKEN_NUMBERS[said.group(1)]), text)


def today() -> datetime.date:
    return datetime.date.today()


def script_language(question: str) -> str | None:
    """A language that has a script of its own. Devanagari and Latin are shared."""
    return next((lang for lang, s in SCRIPTS.items() if s.search(question)), None)


def years(question: str) -> list[int]:
    """Every year written in the question. "2023-24" gives both."""
    question = filters.without_depths(question)
    found = set()
    for whole, short in YEAR.findall(question):
        year = int(whole)
        if not 1900 <= year <= 2100:
            continue
        found.add(year)
        if short and int(short) == (year + 1) % 100:
            found.add(year + 1)
    return sorted(found)


def asked_years(question: str, held: tuple[int, ...]) -> list[int]:
    """Every year meant: "since 2023" and "2023 to 2025" are filled in."""
    named = years(question)
    if not named and (recent := RECENT.search(question)):
        word = key(recent.group(1))
        count = int(word) if word.isdecimal() else NUMBERS.get(word)
        return list(held[-count:]) if count else []
    if len(named) == 1 and SINCE.search(question) and named[0] <= held[-1]:
        return list(range(named[0], held[-1] + 1))
    if len(named) == 2 and RANGE.search(question):
        return list(range(named[0], named[1] + 1))
    return named


def trend_years(question: str, held: tuple[int, ...]) -> list[int]:
    """The years a trend covers. No year means all of them."""
    return asked_years(question, held) or list(held)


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


def names_month(question: str) -> bool:
    return bool(_months(question))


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


def named_limit(question: str, group: str | None = None) -> int | None:
    """How many rows were asked for, as in "top 5" or "दहा जिल्हे".

    A number counts only after a word such as "top", or before talukas or districts
    (`group` says which are listed). So "बता दो", "70%", "last 3 years" and "in two
    districts" are not limits.
    """
    question = re.sub(r"\btop(?=\d)", "top ", question, flags=re.IGNORECASE)
    found = split_words(question)
    keys = [key(word.text) for word in found]
    for at, name in enumerate(keys):
        number = int(name) if name.isdecimal() else NUMBERS.get(name)
        if not number or number > MAX_LIMIT:
            continue
        if NOT_ROWS.match(question, found[at].end):
            continue
        before = keys[at - 1] if at else ""
        if name == "दो" and before in GIVE:  # "बता दो" is "tell me", not "two"
            continue
        if before in LEADS or _counts_rows(found[at + 1 : at + 6], group):
            return number
    return None


def _counts_rows(after: list, group: str | None) -> bool:
    """True when talukas or districts follow, as in "5 most stressed talukas"."""
    for word in after:
        unit, district = UNIT_WORDS.match(word.text), DISTRICT_WORDS.match(word.text)
        if unit or district:
            return group is None or group == ("unit" if unit else "district")
        if key(word.text) in BREAKS:
            return False
    return False


def limit(question: str, group: str | None = None) -> int:
    return named_limit(question, group) or DEFAULT_LIMIT


# "Give water details of Satara" names no figure. Code reads it, not the model: it
# counts only when every word besides the place is on one of these two lists, so
# "rainfall details" or "water quality of Satara" never match.
_TOPIC = {
    key(word)
    for word in word_list(
        "detail details info information overview summary status data water "
        "groundwater about जानकारी विवरण ब्यौरा पानी जल भूजल बारे बारेमें माहिती तपशील "
        "पाणी भूजलाची पाण्याची पाण्याबद्दल भूजलाबद्दल बद्दल jankari jaankari mahiti "
        "pani paani paani bhujal"
    )
}
_FILLER = {
    key(word)
    for word in word_list(
        "give show tell get send me us the a an of on for in please pls other more "
        "all full some is are can could you i want need to know district "
        "taluka tehsil ground का की के को में मुझे बताओ बताइए दो दीजिए दें और अन्य पूरी "
        "सारी जिले ज़िले जिला ज़िला तालुका तालुके चा ची चे च्या मला सांगा द्या इतर अजून "
        "संपूर्ण सर्व जिल्हा जिल्ह्याची जिल्ह्यातील तालुक्याची मधील ka ki ke ko mein mujhe "
        "batao bataiye do aur cha chi che mala sanga dya"
    )
}


def asks_overview(other_words: list[str]) -> bool:
    """True when the words beside a place only ask for its details."""
    return any(w in _TOPIC for w in other_words) and all(
        w in _TOPIC or w in _FILLER for w in other_words
    )


# "How deep is the water now?" is answered from sensors. "Stage of extraction" and
# its Marathi "उपशाची पातळी" are not water levels and do not match.
_WATER_LEVEL = re.compile(
    r"water[ -]?level|water[ -]?table|groundwater level|how deep is the (ground)?water|"
    r"जल ?स्तर|पानी का स्तर|भूजल स्तर|पाण्याची पातळी|पाणी पातळी|जल ?पातळी|भूजल पातळी|"
    r"paani ka (level|star)|jal ?star|panyachi patali|"
    # "पानी कितनी गहराई पर है", "पाणी किती खोलीवर आहे"
    r"(पानी|पाणी|भूजल) (कितनी गहराई|कितना गहरा|कितने नीचे|किती खोल|किती खाली)",
    re.IGNORECASE,
)
# Why, what next, and one person's own well or village are not answered.
_NOT_A_READING = re.compile(
    r"\bwhy\b|\bwill\b|\bpredict|\bforecast|\bfuture\b|\bnext\b|\bvillage\b|\bwell\b|"
    r"borewell|\bmy\b|\bsea\b|क्यों|का घसर|कारण|भविष्य|अगले|पुढ|होईल|(?<![\u0900-\u097F])(गाव|गांव)|विहीर|"
    # Another time than now: today's reading would be the wrong answer.
    r"\btomorrow\b|\byesterday\b|\bsummer\b|\bwinter\b|\bmonsoon\b|\bago\b|\bagle\b|"
    r"\b(last|this) (year|month|week|october)\b|\b(\d+|two|three|five|ten) years\b|"
    r"पिछले|पिछली|मागील|(?<![\u0900-\u097F])(कल|उद्या)(?![\u0900-\u097F])|"
    r"बोअर|कुआँ|कुएँ|माझ्या|मेरे|समुद्र|सागर|"
    # A question about the government rating or the reserve is not a sensor reading.
    r"critical|\bsafe\b|exploit|abundant|reserve|categor|\bstage\b|extract|recharge|"
    r"गंभीर|सुरक्षित|साठा|भंडार|उपश|दोहन",
    re.IGNORECASE,
)


def asks_water_level(question: str) -> bool:
    return bool(_WATER_LEVEL.search(question)) and not _NOT_A_READING.search(question)


_STRESSED = re.compile(
    r"critical|over.?exploit|stressed|worst|scarc|shortage|danger|गंभीर|अति|टंचाई|"
    r"कमतरता|संकट|कमी पानी",
    re.IGNORECASE,
)
_PLENTY = re.compile(
    r"abundan|\\bsafe\\b|plenty|surplus|most water|\\bbest\\b|comfortable|सुरक्षित|"
    r"भरपूर|मुबलक|ज़्यादा पानी|जास्त पाणी",
    re.IGNORECASE,
)
_REPORT = re.compile(
    r"reserve|detail|overview|summary|situation|status|माहिती|जानकारी|साठा|भंडार|"
    r"स्थिति|स्थिती",
    re.IGNORECASE,
)
# These want one particular shape of answer, which the planner gives.
_OTHER_SHAPE = re.compile(
    r"how many|trend|chang|compar|\\bwhy\\b|\\bwill\\b|predict|forecast|\\bsea\\b|"
    r"taluk|tehsil|कितने|किती तालु|तालुक|तालुका|क्यों|का घसर|बदल|समुद्र",
    re.IGNORECASE,
)


def asks_state_report(question: str, names_state: bool) -> bool:
    """True for "how is the state doing, and which districts are worst and best?"."""
    if _OTHER_SHAPE.search(question):
        return False
    if _STRESSED.search(question) and _PLENTY.search(question):
        return True
    return names_state and bool(_REPORT.search(question))


# The two estimates held: (year, month). ingest/build_estimates.py builds these.
SEA_TARGET = (2027, 1)
WATER_TARGET = (2027, 10)


def _keys(text: str) -> set[str]:
    return {key(word) for word in word_list(text)}


# An estimate is given only when every word besides the place is on these lists, so
# anything else asked (why, recharge, my well, salinity, a summer) never matches.
_GUESS = _keys(
    "estimate estimated estimation predict predicted prediction forecast expect "
    "expected likely future अनुमान अनुमानित पूर्वानुमान भविष्यवाणी अंदाज अंदाज़ा अंदाजा"
)
# "How deep will it be", which asks for a guess without saying so.
_FUTURE = _keys("will would going होगा होगी रहेगा रहेगी असेल राहील होईल")
_HOW = _keys("how what कितना कितनी कितने क्या किती काय")
_NEXT = _keys("next coming upcoming अगले अगला अगली आने पुढच्या पुढील पुढचा येत्या येणाऱ्या")
_THIS = _keys("this इस या")
_MONTH = _keys("month महीने महीना महिन्यात महिन्यामध्ये महिन्याचे महिन्याचा महिना")
_YEAR = _keys("year साल वर्ष वर्षी वर्षीच्या वर्षात वर्षाच्या वर्षाचा वर्षाची")
_AFTER_NEXT = _keys("वाले वाला वाली")  # "आने वाले साल"
_COMMON = _keys(
    "a an the of in for at on by to be is are s it its me us please pls can could you "
    "do tell give show say get about value average will how what would going and "
    "और आणि "
    "का की के को में लिए लिये क्या है हैं तक बताओ बताइए बताएं दो दीजिए दें मुझे जरा ज़रा "
    "कर करें करो सकते सकता हो आप होगा होगी रहेगा रहेगी कितना कितनी कितने "
    "चा ची चे च्या साठी मध्ये मधील आहे असेल राहील होईल सांगा द्या करा मला जरा किती काय "
    "शकता का तुम्ही"
)
_WATER_THING = _keys(
    "water groundwater ground पानी पाणी जल भूजल पाण्याची पाण्याचा भूजलाची भूजलाचा "
    "जलस्तर जलपातळी"
)
_WATER_DEPTH = _keys(
    "depth deep level table गहरा गहरी गहराई स्तर जलस्तर खोल खोली खोलीवर पातळी पातळीचा "
    "पातळीची खाली नीचे जलपातळी groundwater भूजल"
)
_WATER = (
    _WATER_THING
    | _WATER_DEPTH
    | _keys(
        "district taluka tehsil जिले ज़िले जिला ज़िला "
        "जिल्हा जिल्ह्यात जिल्ह्याची जिल्ह्यातील तालुका तालुके तालुक्यात तालुक्यातील"
    )
)
_SEA_THING = _keys("sea सागर समुद्र समुद्राचे समुद्राचं समुद्राच्या समुद्राचा समुद्रातील")
_SEA_HEAT = _keys(
    "temperature temperatures warm hot तापमान तापमानाचा तापमानाची गर्म गरम उष्ण"
)
_SEA = (
    _SEA_THING | _SEA_HEAT | _keys("arabian अरब अरबी surface सतह सतही पृष्ठभाग पृष्ठभागाचे")
)


def _after(start: datetime.date, month: int) -> tuple[int, int]:
    """The next time this month comes round, strictly after today."""
    return start.year + (month <= start.month), month


def _is_target(keys: list[str], target: tuple[int, int], sea: bool) -> bool:
    """True when no period is named, or every one named is the target."""
    now = today()
    named_months, named_years, next_month = set(), set(), False
    for at, word in enumerate(keys):
        if month := _month(word):
            named_months.add(month)
        if word.isdecimal():
            named_years.add(int(word))  # any other number is refused here too
        if word in _THIS:  # "this month" is now, "this October" this year's
            unit = keys[at + 1] if at + 1 < len(keys) else ""
            if unit in _MONTH:
                if (now.year, now.month) != target:
                    return False
                next_month = True  # one month is named, as sea needs
            elif (
                (month := _month(unit))
                and (now.year, month) != target
                or unit in _YEAR
                and now.year != target[0]
            ):
                return False
        if word not in _NEXT:
            continue
        rest = [w for w in keys[at + 1 :] if w not in _AFTER_NEXT]
        unit = rest[0] if rest else ""
        if unit in _MONTH:
            next_month = True
            if (now.year + now.month // 12, now.month % 12 + 1) != target:
                return False
        elif unit in _YEAR:
            named_years.add(now.year + 1)
        elif not (month := _month(unit)) or _after(now, month) != target:
            return False
    if named_years - {target[0]} or named_months - {target[1]}:
        return False
    if named_months and _after(now, target[1]) != target:
        return target[1] == now.month and named_years <= {target[0]}
    # A year alone is not one month of the sea.
    return not (sea and named_years and not (named_months or next_month))


_PERIODS = _NEXT | _MONTH | _YEAR | _AFTER_NEXT | _THIS


def estimate_word(name: str) -> bool:
    """True when every word is one of ours, so it was not the name of a place.

    The scanner takes an unknown first word, such as "Forecast", for a place.
    """
    ours = _GUESS | _FUTURE | _COMMON | _PERIODS | _WATER | _SEA
    keys = [key(word.text) for word in split_words(name)]
    return all(w in ours or _month(w) for w in keys)


def asks_estimate(question: str, other_words: list[str]) -> str | None:
    """ "water", "sea" or None. `other_words` are the words that name no place."""
    said = set(other_words)
    future = said & _FUTURE and said & _HOW
    if not (said & _GUESS or future):
        return None
    rest = {w for w in said - _GUESS - _PERIODS if not (_month(w) or w.isdecimal())}
    for kind, allowed, needed, target in (
        ("water", _WATER, (_WATER_THING, _WATER_DEPTH), WATER_TARGET),
        ("sea", _SEA, (_SEA_THING, _SEA_HEAT), SEA_TARGET),
    ):
        if rest <= _COMMON | allowed and all(said & group for group in needed):
            keys = [key(word.text) for word in split_words(question)]
            return kind if _is_target(keys, target, kind == "sea") else None
    return None


# A whole Devanagari word: \b does not count a vowel sign as part of one.
_DV = r"(?<![\u0900-\u097F])"
_END = r"(?![\u0900-\u097F])"
# "Available" is not here: it means all the water that may be taken out.
_LEFT = re.compile(
    r"(?<!on the )\bleft\b(?!\s+(?:out|the|bank|side|hand))|\bleft ?over\b|"
    r"\bremain(?:s|ing)?\b(?!\s+(?:talukas?|districts?|places|years?)\b)|"
    r"\b(?:bacha|bachaa|bachi|bache|shillak|urla|urle|urlela)\b|"
    rf"{_DV}(?:बचा|बची|बचे|बचता|बाकी(?=\s+(?:है|आहे|रहा)))"
    rf"{_END}|शिल्लक|{_DV}उर(?:ले|ला|ली|लं){_END}|{_DV}उरलेल",
    re.IGNORECASE,
)


# "Remain safe" asks about a category, and "how can we save water" uses बचा too.
_REMAINS_AS = re.compile(
    r"\bremain(?:s|ing)?\s+(?:safe|semi|critical|over|saline|high|low)", re.IGNORECASE
)
_HOW_TO = re.compile(
    r"कैसे|कसे|कसा|\bkaise|\bkasa\b|\bkase\b|सकत|शकत|\bsakt|\bshakt", re.IGNORECASE
)


def asks_left(question: str) -> bool:
    """True for "how much water is left": what may be taken out, minus pumped."""
    if _REMAINS_AS.search(question) or _HOW_TO.search(question):
        return False
    return bool(_LEFT.search(question))


_SECTORS = {
    "extract_irrigation_ham": re.compile(
        r"irrigat|\bfarm(?:s|ing)?\b|agricultur|सिंचाई|सिंचन|शेती|खेती|कृषि|कृषी|"
        r"\bsheti|\bkheti|\bsinchai",
        re.IGNORECASE,
    ),
    "extract_domestic_ham": re.compile(
        r"domestic|household|\bhomes\b|घरेलू|घरगुती|\bgharguti|\bgharelu",
        re.IGNORECASE,
    ),
    "extract_industrial_ham": re.compile(
        r"industr|factor(?:y|ies)|उद्योग|औद्योगिक|कारखान|\budyog|\bkarkhan",
        re.IGNORECASE,
    ),
}
# Counts, shares and categories are other questions than "who pumps most for it".
_NOT_AN_AMOUNT = re.compile(
    r"how many|number of|कितने|किती तालु|किती जिल|share|percent|%|प्रतिशत|टक्क|हिस्सा|"
    r"वाटा|critical|exploited|\bsafe\b|गंभीर|सुरक्षित|शोषित|दोहित|"
    r"recharge|extractable|available|\bstage\b|पुनर्भरण|उपलब्ध|स्तर|टप्पा",
    re.IGNORECASE,
)


def sector_ranked(question: str, found: Found) -> str | None:
    """The sector's figure when districts or talukas are to be ranked by one use."""
    if _NOT_AN_AMOUNT.search(question):
        return None
    named = [m for m, pattern in _SECTORS.items() if pattern.search(question)]
    if len(named) != 1 or not (found.lists_districts or found.lists_talukas):
        return None
    inside = [p for p in found.places if p.level != "state"]
    if inside and not (
        len(inside) == 1 and inside[0].level == "district" and found.lists_talukas
    ):
        return None
    if filters.lowest_first(question) is None and not named_limit(question):
        return None
    return named[0]


# A trend asked for in words, not "warmer than the deep water".
_CHANGE = re.compile(
    r"\bwarming\b|\bcooling\b|\btrend|over the years|year (?:by|on) year|every year|"
    r"\b(?:getting|becoming|become|got|growing)\s+(?:\w+\s+)?"
    r"(?:warm|hott?er|cool|cold|salt|saline)|\b(?:rising|risen|increasing|increased|"
    r"decreasing|decreased|falling|warmed|cooled)\b|\bgo(?:ing|ne) (?:up|down)\b|"
    r"गर्म हो|गरम हो|ठंडा हो|बढ़ (?:रह|गय)|बढ़ा|घट (?:रह|गय)|रुझान|साल दर साल|हर साल|"
    rf"(?:गरम|थंड|गार) होत{_END}|तापत|वाढत|वाढल|वर्षानुवर्ष|दरवर्षी|"
    r"\bgaram ho|\bbadh ?(?:rah|gay)|\bvadh(?:at|l)",
    re.IGNORECASE,
)
_BY_MONTH = re.compile(r"\bmonth|महीन|महिन|\bmahin", re.IGNORECASE)
_BY_DEPTH = re.compile(r"depth|deeper|खोली|गहरा|गहराई|खाली जा|नीचे जा", re.IGNORECASE)


def asks_yearly(question: str) -> bool:
    """True for "is the sea getting warmer" and for two or more years compared.

    One month in two years is compared too. Month by month and single years are not.
    """
    if _BY_MONTH.search(question) or len({m for m, _ in _months(question)}) > 1:
        return False
    # The yearly figures are for the surface, so a depth keeps the other views.
    if _BY_DEPTH.search(question) or any(d > 10 for d in filters.depths(question)):
        return False
    named = years(question)
    if len(named) > 1:
        return True
    changing = bool(_CHANGE.search(question))
    return changing and (not named or bool(SINCE.search(question)))
