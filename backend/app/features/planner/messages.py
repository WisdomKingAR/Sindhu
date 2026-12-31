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
    "en": "We hold Arabian Sea profiles from {years} up to the latest update only.",
    "hi": "हमारे पास अरब सागर के प्रोफ़ाइल केवल {years} से पिछले अपडेट तक के हैं।",
    "mr": "आमच्याकडे अरबी समुद्राचे प्रोफाइल {years} पासून शेवटच्या अपडेटपर्यंतच आहेत.",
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

# Buttons. The scanner must read each of these back as the same place.
UNIT_BUTTON: Texts = {
    "en": "{name} taluka, {district} district",
    "hi": "{name} तालुका, {district} ज़िला",
    "mr": "{name} तालुका, {district} जिल्हा",
}
DISTRICT_BUTTON: Texts = {
    "en": "{name} district",
    "hi": "{name} ज़िला",
    "mr": "{name} जिल्हा",
}
NOT_READ: Texts = {
    "en": 'I could not read "{name}" as a place, so this answer leaves it out.',
    "hi": "मैं “{name}” को जगह के रूप में नहीं पढ़ पाया, इसलिए यह उत्तर में शामिल नहीं है।",
    "mr": "“{name}” हे ठिकाण म्हणून मला वाचता आले नाही, म्हणून ते या उत्तरात नाही.",
}
REGION: Texts = {
    "en": (
        "The reports give figures for talukas, districts and the state, not for"
        " {name}. Please name a district."
    ),
    "hi": (
        "रिपोर्ट में तालुका, ज़िले और राज्य के आँकड़े हैं, {name} के नहीं। कृपया किसी ज़िले का नाम लिखें।"
    ),
    "mr": (
        "अहवालात तालुका, जिल्हा आणि राज्याचे आकडे आहेत, {name} यासाठी नाहीत. कृपया"
        " जिल्ह्याचे नाव लिहा."
    ),
}
# Limits other than those of the categories.
SHARE_FILTER: Texts = {
    "en": (
        "I cannot filter by that limit yet. I can list a category: safe (up to 70%),"
        " semi-critical (above 70 to 90%), critical (above 90 to 100%) or"
        " over-exploited (above 100%)."
    ),
    "hi": (
        "मैं अभी इस सीमा से नहीं छाँट सकता। मैं एक श्रेणी की सूची दे सकता हूँ: सुरक्षित (70% तक),"
        " अर्ध-गंभीर (70 से 90%), गंभीर (90 से 100%) या अति-दोहित (100% से अधिक)।"
    ),
    "mr": (
        "मी अजून या मर्यादेनुसार निवड करू शकत नाही. मी एका श्रेणीची यादी देऊ शकतो: सुरक्षित"
        " (70% पर्यंत), अंशतः शोषित (70 ते 90%), शोषित (90 ते 100%) किंवा अतिशोषित"
        " (100% पेक्षा जास्त)."
    ),
}
SHARE_READ: Texts = {
    "en": "I read that limit as the category {name}.",
    "hi": "मैंने उस सीमा को श्रेणी {name} समझा है।",
    "mr": "मी ती मर्यादा {name} ही श्रेणी असे समजलो.",
}
COUNT_RANK: Texts = {
    "en": (
        "I cannot rank districts by how many talukas are in a category yet. I can rank"
        " them by stage of extraction, or count the talukas in one district."
    ),
    "hi": (
        "मैं अभी ज़िलों को किसी श्रेणी के तालुकों की संख्या से क्रम में नहीं लगा सकता। मैं उन्हें दोहन के"
        " स्तर से क्रम में लगा सकता हूँ, या एक ज़िले के तालुके गिन सकता हूँ।"
    ),
    "mr": (
        "मी अजून एखाद्या श्रेणीतील तालुक्यांच्या संख्येनुसार जिल्ह्यांचा क्रम लावू शकत नाही. मी"
        " उपशाच्या पातळीनुसार क्रम लावू शकतो, किंवा एका जिल्ह्यातील तालुके मोजू शकतो."
    ),
}
ONE_DEPTH: Texts = {
    "en": "I can show one depth at a time, so this is the whole profile.",
    "hi": "मैं एक बार में एक ही गहराई दिखा सकता हूँ, इसलिए यह पूरी प्रोफ़ाइल है।",
    "mr": "मी एका वेळी एकच खोली दाखवू शकतो, म्हणून हे संपूर्ण प्रोफाइल आहे.",
}

YEAR_LEFT_OUT: Texts = {
    "en": "You asked about {years}. This answer does not cover it.",
    "hi": "आपने {years} के बारे में पूछा। यह उत्तर उसके बारे में नहीं है।",
    "mr": "तुम्ही {years} बद्दल विचारले. हे उत्तर त्याबद्दल नाही.",
}
PLACE_LEFT_OUT: Texts = {
    "en": "You also named {name}. This answer does not use it.",
    "hi": "आपने {name} का भी नाम लिया। यह उत्तर उसका उपयोग नहीं करता।",
    "mr": "तुम्ही {name} चेही नाव घेतले. हे उत्तर ते वापरत नाही.",
}

SECOND_PLACE: Texts = {
    "en": "I could read only one place. Which places should I compare?",
    "hi": "मुझे केवल एक जगह का नाम समझ आया। किन जगहों की तुलना करनी है?",
    "mr": "मला फक्त एकाच ठिकाणाचे नाव समजले. कोणत्या ठिकाणांची तुलना करायची?",
}

# Why a question is refused, one for each refusing option in choices.py.
REASONS: dict[str, Texts] = {
    "forecast": {
        "en": "I cannot predict that. I only estimate two things: Arabian Sea surface temperature for January 2027, and a district's water depth for October 2027.",
        "hi": "मैं इसका अनुमान नहीं लगा सकता। मैं केवल दो अनुमान देता हूँ: जनवरी 2027 के लिए अरब सागर की सतह का तापमान, और अक्टूबर 2027 के लिए किसी जिले में पानी की गहराई।",
        "mr": "मी याचा अंदाज देऊ शकत नाही. मी फक्त दोन अंदाज देतो: जानेवारी 2027 साठी अरबी समुद्राच्या पृष्ठभागाचे तापमान, आणि ऑक्टोबर 2027 साठी एखाद्या जिल्ह्यातील पाण्याची खोली.",
    },
    "cause": {
        "en": "I cannot explain causes. Our data holds figures, not reasons.",
        "hi": "मैं कारण नहीं बता सकता। हमारे डेटा में आँकड़े हैं, कारण नहीं।",
        "mr": "मी कारणे सांगू शकत नाही. आमच्या माहितीत आकडे आहेत, कारणे नाहीत.",
    },
    "depth": {
        "en": "We do not hold data for a single well or village, only districts.",
        "hi": "हमारे पास किसी एक कुएँ या गाँव का डेटा नहीं है, केवल ज़िलों का है।",
        "mr": "आमच्याकडे एका विहिरीची किंवा गावाची माहिती नाही, फक्त जिल्ह्यांची आहे.",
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

COAST_READ = {
    "en": "I read “near the sea” as the coastal districts. Mumbai has no taluka"
    " assessment.",
    "hi": "“समुद्र के पास” को मैंने तटीय ज़िले माना है। मुंबई का तालुका आकलन नहीं है।",
    "mr": "“समुद्राजवळ” म्हणजे मी किनारपट्टीचे जिल्हे धरले आहेत. मुंबईचे तालुका"
    " मूल्यांकन नाही.",
}
