"""Plain answers to "hello" and "what does semi-critical mean?".

Code picks a fixed sentence from the words. No model is called and no figure is
given. It matches only when every word is expected, so a question naming a place or
asking for a list still goes to the planner.

The Hindi and Marathi were written with an AI tool. A speaker must check them.
"""

from dataclasses import replace

from rapidfuzz import fuzz

from app.core.schema import Language, QueryPlan
from app.features.places.matcher import key
from app.features.places.scan import split_words
from app.features.places.vocabulary import word_list
from app.features.planner import messages
from app.features.planner.result import PlanResult, stop


def _t(en: str, hi: str, mr: str) -> messages.Texts:
    return {"en": en, "hi": hi, "mr": mr}


HELP = _t(
    "Hello. I am Sindhu. I can tell you how much groundwater a district or taluka in "
    "Maharashtra uses and whether that is safe, and the temperature and saltiness of "
    "the Arabian Sea. Try one of these.",
    "नमस्ते। मैं सिंधु हूँ। महाराष्ट्र के किसी ज़िले या तालुका में भूजल का कितना उपयोग "
    "होता है और वह सुरक्षित है या नहीं, और अरब सागर का तापमान और खारापन, यह मैं "
    "बता सकती हूँ।",
    "नमस्कार. मी सिंधू. महाराष्ट्रातील जिल्ह्यात किंवा तालुक्यात भूजल किती वापरले "
    "जाते आणि ते सुरक्षित आहे का, तसेच अरबी समुद्राचे तापमान आणि खारटपणा मी सांगू "
    "शकते.",
)

# One entry per term, checked in this order: "semi critical" before "critical".
MEANINGS: list[tuple[str, messages.Texts]] = [
    (
        "semi critical|semicritical|सेमी क्रिटिकल|अर्ध गंभीर",
        _t(
            "Semi-critical: more than 70 and up to 90 of every 100 litres that can be "
            "taken out in a year are being pumped. Use is getting high.",
            "अर्ध-गंभीर: साल में निकाले जा सकने वाले हर 100 लीटर में से 70 से ज़्यादा और "
            "90 तक लीटर निकाले जा रहे हैं। उपयोग बढ़ रहा है।",
            "अर्ध-गंभीर: वर्षात उपसता येणाऱ्या दर 100 लिटरपैकी 70 पेक्षा जास्त आणि 90 "
            "पर्यंत लिटर उपसले जातात. वापर वाढत आहे.",
        ),
    ),
    (
        "over exploited|overexploited|अति दोहित|अति शोषित",
        _t(
            "Over-exploited: more water is pumped out than can be taken out in a year, "
            "so it is above 100%. Stored water is being used up.",
            "अति-दोहित: साल में जितना पानी निकाला जा सकता है, उससे ज़्यादा निकाला जा "
            "रहा है। जमा पानी घट रहा है।",
            "अति-शोषित: वर्षात जेवढे पाणी उपसता येते त्यापेक्षा जास्त उपसले जात आहे. "
            "साठलेले पाणी कमी होत आहे.",
        ),
    ),
    (
        "critical|क्रिटिकल|गंभीर",
        _t(
            "Critical: more than 90 and up to 100 of every 100 litres that can be taken "
            "out in a year are being pumped. Almost nothing is left to spare.",
            "गंभीर: साल में निकाले जा सकने वाले हर 100 लीटर में से 90 से ज़्यादा लीटर "
            "निकाले जा रहे हैं। लगभग कुछ नहीं बचता।",
            "गंभीर: वर्षात उपसता येणाऱ्या दर 100 लिटरपैकी 90 पेक्षा जास्त लिटर उपसले "
            "जातात. जवळपास काहीच शिल्लक राहत नाही.",
        ),
    ),
    (
        "safe|सुरक्षित",
        _t(
            "Safe: 70 or fewer of every 100 litres that can be taken out in a year are "
            "being pumped. It is about how much is used, not about whether the water is "
            "clean to drink.",
            "सुरक्षित: साल में निकाले जा सकने वाले हर 100 लीटर में से 70 या कम लीटर "
            "निकाले जा रहे हैं। यह उपयोग की मात्रा बताता है, पानी पीने लायक है या नहीं, "
            "यह नहीं।",
            "सुरक्षित: वर्षात उपसता येणाऱ्या दर 100 लिटरपैकी 70 किंवा कमी लिटर उपसले "
            "जातात. हे वापर किती आहे ते सांगते, पाणी पिण्यायोग्य आहे का ते नाही.",
        ),
    ),
    (
        "saline|खारा|क्षारयुक्त|खारे",
        _t(
            "Saline: the groundwater there is salty, so the report gives no usage "
            "figure for it.",
            "खारा: वहाँ का भूजल खारा है, इसलिए रिपोर्ट उसके उपयोग का आँकड़ा नहीं देती।",
            "क्षारयुक्त: तेथील भूजल खारे आहे, म्हणून अहवालात त्याच्या वापराचा आकडा नाही.",
        ),
    ),
    (
        "category|categories|श्रेणी",
        _t(
            "Out of every 100 litres that can be taken out in a year: Safe is 70 or "
            "fewer pumped, Semi-critical up to 90, Critical up to 100, Over-exploited "
            "more than 100. Saline means the water is salty.",
            "साल में निकाले जा सकने वाले हर 100 लीटर में से: सुरक्षित 70 तक, अर्ध-गंभीर "
            "90 तक, गंभीर 100 तक, अति-दोहित 100 से ज़्यादा। खारा यानी पानी खारा है।",
            "वर्षात उपसता येणाऱ्या दर 100 लिटरपैकी: सुरक्षित 70 पर्यंत, अर्ध-गंभीर 90 "
            "पर्यंत, गंभीर 100 पर्यंत, अति-शोषित 100 पेक्षा जास्त. क्षारयुक्त म्हणजे "
            "पाणी खारे आहे.",
        ),
    ),
    (
        "recharge|पुनर्भरण",
        _t(
            "Recharge is the water that goes back into the ground in a year, from rain "
            "and from sources such as canals and tanks.",
            "पुनर्भरण वह पानी है जो साल भर में बारिश, नहरों और तालाबों से ज़मीन में वापस जाता है।",
            "पुनर्भरण म्हणजे वर्षभरात पाऊस, कालवे आणि तलावांतून जमिनीत परत जाणारे पाणी.",
        ),
    ),
    (
        "extraction|stage|stage of extraction|दोहन|उपसा",
        _t(
            "Extraction is the water pumped out of the ground. The stage of extraction "
            "says how many of every 100 litres that can be taken out are pumped.",
            "दोहन यानी ज़मीन से निकाला गया पानी। दोहन का स्तर बताता है कि निकाले जा "
            "सकने वाले हर 100 लीटर में से कितने निकाले जाते हैं।",
            "उपसा म्हणजे जमिनीतून काढलेले पाणी. उपशाची पातळी सांगते की उपसता येणाऱ्या "
            "दर 100 लिटरपैकी किती उपसले जातात.",
        ),
    ),
    (
        "ham|hectare metre|crore litres|crore litre",
        _t(
            "A crore litres is one crore, or 10 million, litres. The reports call the "
            "same amount one hectare metre (ham).",
            "एक करोड़ लीटर को रिपोर्ट में एक हेक्टेयर मीटर (ham) कहा जाता है।",
            "एक कोटी लिटरला अहवालात एक हेक्टर मीटर (ham) म्हणतात.",
        ),
    ),
    (
        "groundwater|ground water|भूजल",
        _t(
            "Groundwater is the water stored under the ground, which we draw with "
            "wells and borewells.",
            "भूजल ज़मीन के नीचे जमा पानी है, जिसे हम कुओं और बोरवेल से निकालते हैं।",
            "भूजल म्हणजे जमिनीखाली साठलेले पाणी, जे आपण विहिरी आणि बोअरवेलमधून काढतो.",
        ),
    ),
]


def _keys(text: str) -> tuple[str, ...]:
    return tuple(word.key for word in split_words(text))


def _phrases(text: str) -> set[tuple[str, ...]]:
    return {_keys(phrase) for phrase in word_list(text)}


ASKS = {
    key(word)
    for word in word_list(
        "what whats mean means meaning define definition explain म्हणजे मतलब अर्थ "
        "matlab mhanje"
    )
}
FILLER = {
    key(word)
    for word in word_list(
        "is are a an the of by does do in simple words please me to water level "
        "category क्या होता है का की के काय आहे पाणी पानी सांगा बताओ"
    )
}
GREETINGS = {
    key(word) for word in word_list("hello hi hey helo namaste namaskar नमस्ते नमस्कार")
}
HELP_PHRASES = _phrases(
    "help|who are you|what are you|what can you do|what do you do|what is this|"
    "how to use|how do i use this|what can i ask|what can i ask you|"
    "तुम क्या कर सकते हो|आप क्या कर सकते हैं|तू काय करू शकतोस|तुम्ही काय करू शकता"
)
AGAIN = _phrases(
    "explain|explain this|explain simply|explain in simple words|"
    "explain in simple language|explain in simple|in simple words|simple words|"
    "what does this mean|what does it mean|what do you mean|i dont understand|"
    "i don't understand|i did not understand|समझ नहीं आया|आसान भाषा में समझाओ|"
    "सरल भाषा में बताओ|सोप्या भाषेत सांगा|मला समजले नाही"
)
MARATHI = {
    key(w)
    for w in word_list(
        "म्हणजे काय आहे सांगा सोप्या समजले शकता नमस्कार किती पातळी पाणी पाण्याची मधील "
        "असेल राहील खोल पुढच्या पुढील येत्या"
    )
}


def devanagari_language(words: tuple[str, ...]) -> Language:
    if not any("ऀ" <= letter <= "ॿ" for word in words for letter in word):
        return "en"
    return "mr" if MARATHI & set(words) else "hi"


def _meaning(words: tuple[str, ...]) -> messages.Texts | None:
    joined = f" {' '.join(words)} "
    for names, texts in MEANINGS:
        for name in names.split("|"):
            term = _keys(name)
            if f" {' '.join(term)} " not in joined:
                continue
            rest = [w for w in words if w not in term]
            asked = any(w in ASKS for w in rest)
            return texts if asked and all(w in ASKS | FILLER for w in rest) else None
    return None


# "translate it to english", "say that in Marathi", "हिंदी में बताओ"
TARGETS: dict[str, Language] = {
    key(word): language
    for language, words in {
        "en": "english angrezi इंग्रजी इंग्रजीत इंग्लिश अंग्रेजी अंग्रेज़ी अंग्रेज़ी",
        "hi": "hindi हिंदी हिन्दी हिंदीत हिंदीमध्ये",
        "mr": "marathi मराठी मराठीत",
        "gu": "gujarati गुजराती",
        "kn": "kannada कन्नड़ कन्नड",
        "kok": "konkani कोंकणी",
        "ml": "malayalam मलयालम",
    }.items()
    for word in word_list(words)
}
AROUND = {
    key(word)
    for word in word_list(
        "translate translation it this that the above previous last answer reply "
        "result to in into please pls can you could me say tell give show same "
        "again language का की को में मध्ये यह इसे इसको ऊपर वाला उत्तर जवाब अनुवाद करो "
        "करें कीजिए बताओ बताइए हे ते वरील भाषांतर करा सांगा द्या"
    )
}
NOTHING_TO_TRANSLATE = _t(
    "Ask a question first. Then I can give that answer in English, Hindi or Marathi.",
    "पहले कोई सवाल पूछें। फिर मैं वह उत्तर अंग्रेज़ी, हिंदी या मराठी में दे सकती हूँ।",
    "आधी एखादा प्रश्न विचारा. मग मी ते उत्तर इंग्रजी, हिंदी किंवा मराठीत देऊ शकते.",
)


def _asks_translation(words: tuple[str, ...]) -> bool:
    """Only words about translating. A typo such as "trnslate" still counts."""
    others = [w for w in words if w not in TARGETS and w not in AROUND]
    if any(fuzz.ratio(w, "translate") < 80 for w in others):
        return False
    named = any(w in TARGETS for w in words)
    return named or bool(others) or "translate" in words or "अनुवाद" in words


def _translation(
    words: tuple[str, ...], language: Language, previous: QueryPlan | None
) -> PlanResult:
    """The same question in another language. Code rebuilds it, so no figure moves."""
    target = next((TARGETS[w] for w in words if w in TARGETS), "en")
    if previous is None:
        return stop("clarify", language, NOTHING_TO_TRANSLATE)
    return PlanResult(QueryPlan(**previous.model_dump() | {"language": target}))


def explain(
    question: str, chosen: Language | None, previous: QueryPlan | None
) -> PlanResult | None:
    """A fixed plain answer, or None when this is a question for the planner."""
    words = _keys(question)
    if not words:
        return None
    language = chosen or devanagari_language(words)
    if language not in ("en", "hi", "mr"):
        language = "en"
    if _asks_translation(words):
        return _translation(words, language, previous)
    if words in HELP_PHRASES or set(words) <= GREETINGS:
        result = stop("clarify", language, HELP, pending=previous)
        return replace(result, suggestions=messages.SUGGESTIONS[language])
    if words in AGAIN:
        if previous and previous.estimate:  # say the same guess again
            return PlanResult(
                QueryPlan(**previous.model_dump() | {"language": language})
            )
        ground = previous and previous.domain == "groundwater"
        if ground and len(previous.places) == 1:
            again = previous.model_dump() | {
                "language": language,
                "intent": "value",
                "metric": "stage_pct",
                "category": None,
                "group_by": None,
                "overview": True,
            }
            return PlanResult(QueryPlan(**again))
        texts = dict(MEANINGS)["category|categories|श्रेणी"]
        return stop("clarify", language, texts, pending=previous)
    if texts := _meaning(words):
        return stop("clarify", language, texts, pending=previous)
    return None
