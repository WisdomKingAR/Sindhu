"""Sentences in en, hi and mr. Code fills every number; no model writes these."""

LANGUAGES = ("en", "hi", "mr")

TEXT = {
    "en": {
        "temp_c": "Temperature (°C)",
        "psal": "Salinity (PSS-78)",
        "pressure": "Pressure (dbar)",
        "month": "Month",
        "float": "Float WMO id (last profile date)",
        "profiles": "Profiles",
        "lat": "Last latitude (°N)",
        "lon": "Last longitude (°E)",
        "profile": (
            "Arabian Sea, {period}: average {label} is {first} at {top} dbar and"
            " {last} at {bottom} dbar, from {n} profiles by {f} floats."
        ),
        "at_depth": (
            "Arabian Sea, {period}: average {label} at {depth} dbar is {value}, from"
            " {n} profiles by {f} floats."
        ),
        "whole_profile": (
            "Depth is read as pressure: 1 m is close to 1 dbar. The chart shows all"
            " depths."
        ),
        "readings_end": (
            "Our readings stop at about 500 dbar, so a profile ending from {end} dbar"
            " down counts with its deepest reading."
        ),
        "no_depth": (
            "I have no average for {depth} dbar, so this is the profile we do have."
        ),
        "no_depth_here": (
            "This answer is not for {depth} dbar. I can give one depth only as a depth"
            " profile."
        ),
        "timeseries": (
            "Arabian Sea near the surface (top {surface} dbar), {period}: monthly"
            " average {label} ranged from {low} ({low_month}) to {high}"
            " ({high_month}), from {n} profiles by {f} floats."
        ),
        "float_map": (
            "Arabian Sea, {period}: {f} Argo floats recorded {n} profiles. The table"
            " gives each float's last position."
        ),
        "latest": "No period was asked for, so this shows {year}, the latest held.",
        "partial": "We hold {start} to {end}. Dates outside that are not included.",
        "offshore": (
            "Argo floats are offshore. This is not coastal water and does not explain"
            " groundwater."
        ),
        "mixed": (
            "This averages different places and seasons. Some levels use fewer"
            " profiles than others."
        ),
        "empty_months": "Months with no profile are left empty.",
        "bad_salinity": (
            "Salinity from float {wmo} is left out: its readings are far lower than the"
            " rest, so we treat its sensor as faulty."
        ),
        "place": "This is for the whole Arabian Sea box, not for a named place.",
        "no_data": "No ocean data is loaded.",
        "no_period": "We hold Arabian Sea data from {start} to {end} only.",
        "unsupported": (
            "For the ocean I can show depth profiles, change over time and float"
            " positions."
        ),
    },
    "hi": {
        "temp_c": "तापमान (°C)",
        "psal": "लवणता (PSS-78)",
        "pressure": "दाब (dbar)",
        "month": "महीना",
        "float": "फ्लोट WMO आईडी (आखिरी प्रोफ़ाइल की तारीख)",
        "profiles": "प्रोफ़ाइल",
        "lat": "आखिरी अक्षांश (°N)",
        "lon": "आखिरी देशांतर (°E)",
        "profile": (
            "अरब सागर, {period}: औसत {label} {top} dbar पर {first} और {bottom} dbar पर"
            " {last} है। आधार: {f} फ्लोट की {n} प्रोफ़ाइल।"
        ),
        "at_depth": (
            "अरब सागर, {period}: {depth} dbar पर औसत {label} {value} है। आधार: {f} फ्लोट की"
            " {n} प्रोफ़ाइल।"
        ),
        "whole_profile": (
            "गहराई को दाब के रूप में पढ़ा है: 1 मीटर लगभग 1 dbar है। चार्ट में सभी गहराइयाँ हैं।"
        ),
        "readings_end": (
            "हमारे आँकड़े लगभग 500 dbar पर खत्म होते हैं, इसलिए {end} dbar या उससे नीचे"
            " खत्म होने वाली प्रोफ़ाइल का सबसे गहरा आँकड़ा गिना गया है।"
        ),
        "no_depth": "{depth} dbar का औसत नहीं है, इसलिए यह उपलब्ध प्रोफ़ाइल है।",
        "no_depth_here": (
            "यह उत्तर {depth} dbar का नहीं है। एक गहराई का मान मैं केवल गहराई की प्रोफ़ाइल में दे"
            " सकता हूँ।"
        ),
        "timeseries": (
            "अरब सागर की सतह के पास (ऊपरी {surface} dbar), {period}: मासिक औसत {label}"
            " {low} ({low_month}) से {high} ({high_month}) के बीच रहा। आधार: {f}"
            " फ्लोट की {n} प्रोफ़ाइल।"
        ),
        "float_map": (
            "अरब सागर, {period}: {f} आर्गो फ्लोट ने {n} प्रोफ़ाइल दर्ज कीं। तालिका में हर"
            " फ्लोट की आखिरी स्थिति है।"
        ),
        "latest": "कोई अवधि नहीं पूछी गई, इसलिए सबसे नया उपलब्ध साल {year} दिखाया है।",
        "partial": (
            "हमारे पास {start} से {end} तक का डेटा है। उसके बाहर की तारीखें शामिल नहीं हैं।"
        ),
        "offshore": (
            "आर्गो फ्लोट तट से दूर होते हैं। यह तटीय पानी नहीं है और इससे भूजल की व्याख्या नहीं होती।"
        ),
        "mixed": ("इस औसत में अलग-अलग जगहें और मौसम शामिल हैं। कुछ स्तरों पर कम प्रोफ़ाइल हैं।"),
        "empty_months": "जिन महीनों में कोई प्रोफ़ाइल नहीं है, वे खाली छोड़े गए हैं।",
        "bad_salinity": (
            "फ्लोट {wmo} की लवणता शामिल नहीं है: उसके मान बाकी से बहुत कम हैं, इसलिए हम"
            " उसके सेंसर को खराब मानते हैं।"
        ),
        "place": "यह पूरे अरब सागर क्षेत्र के लिए है, किसी एक जगह के लिए नहीं।",
        "no_data": "समुद्र का कोई डेटा लोड नहीं है।",
        "no_period": "हमारे पास अरब सागर का डेटा सिर्फ़ {start} से {end} तक का है।",
        "unsupported": (
            "समुद्र के लिए मैं गहराई के साथ प्रोफ़ाइल, समय के साथ बदलाव और फ्लोट की"
            " स्थिति दिखा सकता हूँ।"
        ),
    },
    "mr": {
        "temp_c": "तापमान (°C)",
        "psal": "क्षारता (PSS-78)",
        "pressure": "दाब (dbar)",
        "month": "महिना",
        "float": "फ्लोट WMO आयडी (शेवटच्या प्रोफाइलची तारीख)",
        "profiles": "प्रोफाइल",
        "lat": "शेवटचे अक्षांश (°N)",
        "lon": "शेवटचे रेखांश (°E)",
        "profile": (
            "अरबी समुद्र, {period}: सरासरी {label} {top} dbar वर {first} आणि {bottom}"
            " dbar वर {last} आहे. आधार: {f} फ्लोटचे {n} प्रोफाइल."
        ),
        "at_depth": (
            "अरबी समुद्र, {period}: {depth} dbar वर सरासरी {label} {value} आहे. आधार: {f}"
            " फ्लोटचे {n} प्रोफाइल."
        ),
        "whole_profile": (
            "खोली दाब म्हणून वाचली आहे: 1 मीटर म्हणजे सुमारे 1 dbar. आलेखात सर्व खोल्या आहेत."
        ),
        "readings_end": (
            "आमची मोजमापे सुमारे 500 dbar वर संपतात, म्हणून {end} dbar किंवा त्याखाली"
            " संपणाऱ्या प्रोफाइलचे सर्वात खोल मोजमाप धरले आहे."
        ),
        "no_depth": "{depth} dbar ची सरासरी नाही, म्हणून हे उपलब्ध प्रोफाइल आहे.",
        "no_depth_here": (
            "हे उत्तर {depth} dbar साठी नाही. एका खोलीचे मूल्य मी फक्त खोलीनुसार प्रोफाइलमध्ये"
            " देऊ शकतो."
        ),
        "timeseries": (
            "अरबी समुद्राच्या पृष्ठभागाजवळ (वरचे {surface} dbar), {period}: मासिक सरासरी"
            " {label} {low} ({low_month}) ते {high} ({high_month}) दरम्यान होते. आधार:"
            " {f} फ्लोटचे {n} प्रोफाइल."
        ),
        "float_map": (
            "अरबी समुद्र, {period}: {f} आर्गो फ्लोटनी {n} प्रोफाइल नोंदवले. तक्त्यात"
            " प्रत्येक फ्लोटची शेवटची जागा दिली आहे."
        ),
        "latest": "कालावधी विचारला नाही, म्हणून उपलब्ध असलेले सर्वात नवे वर्ष {year} दाखवले आहे.",
        "partial": (
            "आमच्याकडे {start} ते {end} पर्यंतचा डेटा आहे. त्याबाहेरील तारखा धरलेल्या नाहीत."
        ),
        "offshore": (
            "आर्गो फ्लोट किनाऱ्यापासून दूर असतात. हे किनारी पाणी नाही आणि यावरून भूजलाचे"
            " स्पष्टीकरण मिळत नाही."
        ),
        "mixed": ("या सरासरीत वेगवेगळ्या जागा आणि ऋतू आहेत. काही स्तरांवर कमी प्रोफाइल आहेत."),
        "empty_months": "ज्या महिन्यांत प्रोफाइल नाही ते रिकामे ठेवले आहेत.",
        "bad_salinity": (
            "फ्लोट {wmo} ची क्षारता धरलेली नाही: त्याची मोजमापे इतरांपेक्षा खूप कमी आहेत,"
            " म्हणून आम्ही त्याचा सेन्सर सदोष मानतो."
        ),
        "place": "हे संपूर्ण अरबी समुद्र क्षेत्रासाठी आहे, एखाद्या ठिकाणासाठी नाही.",
        "no_data": "समुद्राचा कोणताही डेटा भरलेला नाही.",
        "no_period": "आमच्याकडे अरबी समुद्राचा डेटा फक्त {start} ते {end} पर्यंतचा आहे.",
        "unsupported": (
            "समुद्रासाठी मी खोलीनुसार प्रोफाइल, काळानुसार बदल आणि फ्लोटची जागा दाखवू शकतो."
        ),
    },
}

ENGLISH_ONLY = (
    "Ocean answers are written in English, Hindi and Marathi only, so this one is in"
    " English."
)
