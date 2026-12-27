"""Write an answer the way it should be read aloud.

The speech model cannot be trusted with digits, so code turns every number and
unit into words first. Numbers come from the indic-numtowords library; the words
for point, percent and the units are listed here. Nothing is spoken if a digit is
left over.

The words in this file were written with an AI tool and no speaker has checked
them (docs/15).
"""

import re

LANGUAGES = ("en", "hi", "mr", "gu", "kn", "kok", "ml")
MAX_WHOLE = 999_999_999

# In the order of LANGUAGES.
WORDS = {
    "point": "point|दशमलव|दशांश|પોઈન્ટ|ಪಾಯಿಂಟ್|पॉयंट|പോയിന്റ്",
    "minus": "minus|माइनस|उणे|માઈનસ|ಮೈನಸ್|उणें|മൈനസ്",
    "%": "percent|प्रतिशत|टक्के|ટકા|ಶೇಕಡಾ|टक्के|ശതമാനം",
    "ham": (
        "hectare metres|हेक्टेयर मीटर|हेक्टर मीटर|હેક્ટર મીટર|ಹೆಕ್ಟೇರ್ ಮೀಟರ್|हेक्टर मीटर|ഹെക്ടർ മീറ്റർ"
    ),
    "dbar": "decibars|डेसीबार|डेसिबार|ડેસિબાર|ಡೆಸಿಬಾರ್|डेसिबार|ഡെസിബാർ",
    "°C": (
        "degrees Celsius|डिग्री सेल्सियस|अंश सेल्सिअस|ડિગ્રી સેલ્સિયસ|"
        "ಡಿಗ್ರಿ ಸೆಲ್ಸಿಯಸ್|अंश सेल्सिअस|ഡിഗ്രി സെൽഷ്യസ്"
    ),
    "°N": "degrees north|डिग्री उत्तर|अंश उत्तर|ડિગ્રી ઉત્તર|ಡಿಗ್ರಿ ಉತ್ತರ|अंश उत्तर|ഡിഗ്രി വടക്ക്",
    "°E": "degrees east|डिग्री पूर्व|अंश पूर्व|ડિગ્રી પૂર્વ|ಡಿಗ್ರಿ ಪೂರ್ವ|अंश उदेंत|ഡിഗ്രി കിഴക്ക്",
}
WORDS = {k: dict(zip(LANGUAGES, v.split("|"), strict=True)) for k, v in WORDS.items()}
PERCENT_FIRST = {"kn"}  # ಶೇಕಡಾ comes before the number

# indic-numtowords 1.1.0 gets Kannada wrong: it reads 83 as 82, and 110, 120 ... 190
# as one and the same words. So only its words below 100 are used, with 83 put
# right, and larger numbers are built here: "two thousand, five hundred, ...".
# That is clear but stiffer than a speaker would say it.
KANNADA_FIXES = {83: "ಎಂಬತ್ತಮೂರು"}
KANNADA_GROUPS = ((10_000_000, "ಕೋಟಿ"), (100_000, "ಲಕ್ಷ"), (1000, "ಸಾವಿರ"), (100, "ನೂರು"))

FIGURE = re.compile(
    r"(?P<sign>(?<![\w)])[-−])?(?P<number>\d+(?:,\d+)*(?:\.\d+)?)"
    r"(?:\s?(?P<unit>%|°[CNE]|(?:ham|dbar)\b))?"
)
LONE_UNIT = re.compile(r"°[CNE]|\b(?:ham|dbar)\b|%")


class Unspeakable(ValueError):
    """The text holds a figure we cannot put into words."""


def _kannada(whole: int, num2words) -> str:
    if whole < 100:
        return KANNADA_FIXES.get(whole) or num2words(whole, lang="kn")
    parts = []
    for size, name in KANNADA_GROUPS:
        count, whole = divmod(whole, size)
        if count:
            parts.append(f"{_kannada(count, num2words)} {name}")
    if whole:
        parts.append(_kannada(whole, num2words))
    return " ".join(parts)


def number_words(whole: int, language: str) -> str:
    from indic_numtowords import num2words

    if whole > MAX_WHOLE:
        raise Unspeakable("The number is too large.")
    if language == "kn":
        return _kannada(whole, num2words)
    words = num2words(whole, lang=language)
    # The library spells the Marathi thousand the Hindi way.
    return words.replace("हज़ार", "हजार") if language == "mr" else words


def _figure(found: re.Match, language: str) -> str:
    whole, _, decimals = found["number"].replace(",", "").partition(".")
    words = [number_words(int(whole), language)]
    if decimals:
        words.append(WORDS["point"][language])
        words += [number_words(int(digit), language) for digit in decimals]
    if found["sign"]:
        words.insert(0, WORDS["minus"][language])
    if unit := found["unit"]:
        word = WORDS[unit][language]
        first = unit == "%" and language in PERCENT_FIRST
        words.insert(0 if first else len(words), word)
    return " ".join(words)


def spoken(text: str, language: str) -> str:
    """The same sentence with every figure written as words."""
    said = FIGURE.sub(lambda m: f" {_figure(m, language)} ", text)
    said = LONE_UNIT.sub(lambda m: f" {WORDS[m.group()][language]} ", said)
    if any(letter.isdigit() for letter in said):
        raise Unspeakable("A figure was not put into words.")
    said = re.sub(r"\s*\(\s*", ", ", said).replace(")", "")
    said = " ".join(said.split())
    return re.sub(r" ([.,:;!?।])", r"\1", said).strip(" ,")
