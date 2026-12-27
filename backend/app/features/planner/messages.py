"""Fixed sentences for clarify and refuse. English is used for the other languages.

The Hindi and Marathi were written with an AI tool. A team member who speaks each
language must check them before they are shown to anyone.
"""

from app.core.schema import Language

Texts = dict[str, str]

UNCLEAR: Texts = {
    "en": "I could not understand that. Please name a place and what you want to know.",
    "hi": "मैं यह समझ नहीं पाया। कृपया जगह का नाम और आप क्या जानना चाहते हैं, यह लिखें।",
    "mr": "मला हे समजले नाही. कृपया ठिकाणाचे नाव आणि तुम्हाला काय हवे आहे ते लिहा.",
}
WHICH_PLACE: Texts = {
    "en": "Which district or taluka do you mean?",
    "hi": "आप किस जिले या तालुका के बारे में पूछ रहे हैं?",
    "mr": "तुम्ही कोणत्या जिल्ह्याबद्दल किंवा तालुक्याबद्दल विचारत आहात?",
}
SAME_NAME: Texts = {
    "en": "More than one place matches {name}. Which one do you mean?",
    "hi": "{name} नाम से एक से ज़्यादा जगहें मिलती हैं। आप किसके बारे में पूछ रहे हैं?",
    "mr": "{name} या नावाशी एकापेक्षा जास्त ठिकाणे जुळतात. तुम्हाला कोणते हवे आहे?",
}
NOT_FOUND: Texts = {
    "en": "I could not find {name} in our data. Did you mean another place?",
    "hi": "हमारे डेटा में {name} नहीं मिला। क्या आपका मतलब किसी और जगह से था?",
    "mr": "आमच्या माहितीत {name} सापडले नाही. तुम्हाला दुसरे ठिकाण म्हणायचे होते का?",
}
CANNOT_ANSWER: Texts = {
    "en": "I cannot answer that from the published groundwater and ocean data we hold.",
    "hi": "हमारे पास मौजूद प्रकाशित भूजल और समुद्री डेटा से मैं इसका उत्तर नहीं दे सकता।",
    "mr": "आमच्याकडील प्रकाशित भूजल आणि सागरी माहितीवरून मी याचे उत्तर देऊ शकत नाही.",
}
PLACE_NOT_HELD: Texts = {
    "en": "We hold groundwater data for Maharashtra only.",
    "hi": "हमारे पास केवल महाराष्ट्र का भूजल डेटा है।",
    "mr": "आमच्याकडे फक्त महाराष्ट्राची भूजल माहिती आहे.",
}
OCEAN_YEAR_NOT_HELD: Texts = {
    "en": "We hold Arabian Sea profiles for {years} only.",
    "hi": "हमारे पास अरब सागर के केवल {years} के प्रोफ़ाइल हैं।",
    "mr": "आमच्याकडे अरबी समुद्राचे फक्त {years} चे प्रोफाइल आहेत.",
}
YEAR_NOT_HELD: Texts = {
    "en": "We hold groundwater assessments for {years} only.",
    "hi": "हमारे पास केवल {years} के भूजल आकलन हैं।",
    "mr": "आमच्याकडे फक्त {years} ची भूजल मूल्यांकने आहेत.",
}
READ_AS_DISTRICT: Texts = {
    "en": "{name} is also a taluka. This is for the whole district.",
    "hi": "{name} नाम का तालुका भी है। यह जानकारी पूरे जिले की है।",
    "mr": "{name} नावाचा तालुकाही आहे. ही माहिती संपूर्ण जिल्ह्याची आहे.",
}
READ_AS_PLACE: Texts = {
    "en": "I read {typed} as {name}.",
    "hi": "मैंने {typed} को {name} समझा है।",
    "mr": "मी {typed} हे {name} असे समजलो.",
}

SECOND_PLACE: Texts = {
    "en": "I could read only one place. Which places should I compare?",
    "hi": "मुझे केवल एक जगह का नाम समझ आया। किन जगहों की तुलना करनी है?",
    "mr": "मला फक्त एकाच ठिकाणाचे नाव समजले. कोणत्या ठिकाणांची तुलना करायची?",
}

# Why a question is refused, one for each refusing option in choices.py.
REASONS: dict[str, Texts] = {
    "forecast": {
        "en": "I cannot predict the future. We hold only published past figures.",
        "hi": "मैं भविष्य का अनुमान नहीं लगा सकता। हमारे पास केवल प्रकाशित पुराने आँकड़े हैं।",
        "mr": "मी भविष्याचा अंदाज देऊ शकत नाही. आमच्याकडे फक्त प्रकाशित जुनी आकडेवारी आहे.",
    },
    "cause": {
        "en": "I cannot explain causes. Our data holds figures, not reasons.",
        "hi": "मैं कारण नहीं बता सकता। हमारे डेटा में आँकड़े हैं, कारण नहीं।",
        "mr": "मी कारणे सांगू शकत नाही. आमच्या माहितीत आकडे आहेत, कारणे नाहीत.",
    },
    "depth": {
        "en": "We do not hold water depth or data for a single well or village.",
        "hi": "हमारे पास पानी की गहराई या किसी एक कुएँ या गाँव का डेटा नहीं है।",
        "mr": "आमच्याकडे पाण्याची खोली किंवा एका विहिरीची वा गावाची माहिती नाही.",
    },
    "advice": {
        "en": "I cannot give legal, permit or policy advice.",
        "hi": "मैं कानून, अनुमति या नीति पर सलाह नहीं दे सकता।",
        "mr": "मी कायदा, परवानगी किंवा धोरणाबाबत सल्ला देऊ शकत नाही.",
    },
    "other_data": {
        "en": (
            "We do not hold that measurement. We hold groundwater assessments, and sea "
            "temperature and salinity."
        ),
        "hi": "यह माप हमारे पास नहीं है। हमारे पास भूजल आकलन, और समुद्र का तापमान और लवणता है।",
        "mr": "ही मोजणी आमच्याकडे नाही. आमच्याकडे भूजल मूल्यांकन, आणि समुद्राचे तापमान व क्षारता आहे.",
    },
    "outside": PLACE_NOT_HELD,
    "other_sea": {
        "en": "We hold ocean data for the Arabian Sea only.",
        "hi": "हमारे पास केवल अरब सागर का समुद्री डेटा है।",
        "mr": "आमच्याकडे फक्त अरबी समुद्राची सागरी माहिती आहे.",
    },
    "unrelated": CANNOT_ANSWER,
}

# Questions we can answer, offered after a refusal.
SUGGESTIONS: dict[str, list[str]] = {
    "en": [
        "What is the stage of extraction in Satara district?",
        "Compare Pune and Solapur districts",
        "How many talukas in Maharashtra are critical?",
    ],
    "hi": [
        "सातारा जिले में भूजल दोहन का स्तर कितना है?",
        "पुणे और सोलापुर जिलों की तुलना करें",
        "महाराष्ट्र में कितने तालुका क्रिटिकल हैं?",
    ],
    "mr": [
        "सातारा जिल्ह्यात भूजल उपशाची पातळी किती आहे?",
        "पुणे आणि सोलापूर जिल्ह्यांची तुलना करा",
        "महाराष्ट्रात किती तालुके क्रिटिकल आहेत?",
    ],
}


def say(texts: Texts, language: Language, **values: str) -> str:
    # replace, not format: a typed name may itself contain braces.
    sentence = texts.get(language, texts["en"])
    for slot, value in values.items():
        sentence = sentence.replace("{" + slot + "}", value)
    return sentence
