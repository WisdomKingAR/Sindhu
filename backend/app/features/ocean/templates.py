"""Sentences in en, hi and mr. Code fills every number; no model writes these."""

LANGUAGES = ("en", "hi", "mr")

MONTHS = {
    "en": [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ],
    "hi": [
        "जनवरी",
        "फ़रवरी",
        "मार्च",
        "अप्रैल",
        "मई",
        "जून",
        "जुलाई",
        "अगस्त",
        "सितंबर",
        "अक्टूबर",
        "नवंबर",
        "दिसंबर",
    ],
    "mr": [
        "जानेवारी",
        "फेब्रुवारी",
        "मार्च",
        "एप्रिल",
        "मे",
        "जून",
        "जुलै",
        "ऑगस्ट",
        "सप्टेंबर",
        "ऑक्टोबर",
        "नोव्हेंबर",
        "डिसेंबर",
    ],
}


def month_name(month: str, lang: str) -> str:
    """ "2026-05" as "May 2026"."""
    year, number = month.split("-")
    return f"{MONTHS[lang][int(number) - 1]} {year}"


TEXT = {
    "en": {
        "temp_c": "water temperature (°C)",
        "psal": "saltiness (about grams of salt in a kilogram of water)",
        "pressure": "Depth in metres (approximate)",
        "month": "Month",
        "float": "Float WMO id (last profile date)",
        "profiles": "Profiles",
        "lat": "Last latitude (°N)",
        "lon": "Last longitude (°E)",
        "profile": "Arabian Sea, {period}: the {label} is {first} near the surface and {last} about {bottom} metres down. Based on {n} readings by {f} floating instruments.",
        "at_depth": "Arabian Sea, {period}: about {depth} metres down, the {label} is {value}. Based on {n} readings by {f} floating instruments.",
        "whole_profile": "Depth here is approximate. The chart shows all depths.",
        "readings_end": "Our readings stop at about 500 metres, so one that reaches {end} metres or more counts with its deepest value.",
        "no_depth": "I have no average for {depth} metres, so this shows all the depths we have.",
        "no_depth_here": "This answer is not for {depth} metres. Ask how it changes with depth to get one depth.",
        "timeseries": "Near the top of the Arabian Sea, {period}: the {label} was highest in {high_month} ({high}) and lowest in {low_month} ({low}). Based on {n} readings by {f} floating instruments.",
        "float_map": "Arabian Sea, {period}: {f} floating instruments took {n} readings. The table shows where each one was last.",
        "latest": "No period was asked for, so this shows {year}, the latest held.",
        "partial": "We hold {start} to {end}. Dates outside that are not included.",
        "offshore": "These readings are from far out at sea, not the coast, and say nothing about groundwater.",
        "mixed": "This is an average over many places and months.",
        "empty_months": "Months with no profile are left empty.",
        "bad_salinity": "One instrument ({wmo}) had a faulty salt sensor, so its salt readings are left out.",
        "place": "This is for the whole Arabian Sea box, not for the area near {place}.",
        "no_year": "We hold no sea data for {years}.",
        "pooled": "The years {years} are put together in one average here.",
        "year": "Year",
        "floats": "Floating instruments",
        "year_figure": "{year}: {value} ({f} floating instruments)",
        "yearly": "Near the top of the Arabian Sea, the {label}, year by year: {figures}. These figures alone do not show a long-term trend.",
        "float_counts": "The number of floating instruments differs from year to year, so compare the years with care.",
        "counted": "Only these months are counted: {parts}.",
        "no_data": "No ocean data is loaded.",
        "no_period": "We hold Arabian Sea data from {start} to {end} only.",
        "unsupported": (
            "For the ocean I can show depth profiles, change over time and float"
            " positions."
        ),
    },
    "hi": {
        "temp_c": "पानी का तापमान (°C)",
        "psal": "खारापन (एक किलो पानी में लगभग इतने ग्राम नमक)",
        "pressure": "गहराई, मीटर में (लगभग)",
        "month": "महीना",
        "float": "फ्लोट WMO आईडी (आखिरी प्रोफ़ाइल की तारीख)",
        "profiles": "प्रोफ़ाइल",
        "lat": "आखिरी अक्षांश (°N)",
        "lon": "आखिरी देशांतर (°E)",
        "profile": "अरब सागर, {period}: {label} सतह के पास {first} और लगभग {bottom} मीटर नीचे {last} है। आधार: तैरते यंत्रों ({f}) की {n} रीडिंग।",
        "at_depth": "अरब सागर, {period}: लगभग {depth} मीटर नीचे {label} {value} है। आधार: तैरते यंत्रों ({f}) की {n} रीडिंग।",
        "whole_profile": "यहाँ गहराई अनुमानित है। चार्ट में सभी गहराइयाँ हैं।",
        "readings_end": "हमारी रीडिंग लगभग 500 मीटर पर खत्म होती हैं, इसलिए {end} मीटर या नीचे तक पहुँचने वाली रीडिंग का सबसे गहरा मान गिना गया है।",
        "no_depth": "{depth} मीटर का औसत नहीं है, इसलिए सभी उपलब्ध गहराइयाँ दिखाई हैं।",
        "no_depth_here": "यह उत्तर {depth} मीटर का नहीं है। एक गहराई के लिए पूछें कि गहराई के साथ यह कैसे बदलता है।",
        "timeseries": "अरब सागर की सतह के पास, {period}: {label} {high_month} में सबसे ज़्यादा ({high}) और {low_month} में सबसे कम ({low}) रहा। आधार: तैरते यंत्रों ({f}) की {n} रीडिंग।",
        "float_map": "अरब सागर, {period}: {f} तैरते यंत्रों ने {n} रीडिंग लीं। तालिका में हर यंत्र की आख़िरी जगह है।",
        "latest": "कोई अवधि नहीं पूछी गई, इसलिए सबसे नया उपलब्ध साल {year} दिखाया है।",
        "partial": (
            "हमारे पास {start} से {end} तक का डेटा है। उसके बाहर की तारीखें शामिल नहीं हैं।"
        ),
        "offshore": "ये रीडिंग तट से दूर समुद्र की हैं और भूजल के बारे में कुछ नहीं बतातीं।",
        "mixed": "यह कई जगहों और महीनों का औसत है।",
        "empty_months": "जिन महीनों में कोई प्रोफ़ाइल नहीं है, वे खाली छोड़े गए हैं।",
        "bad_salinity": "एक यंत्र ({wmo}) का नमक सेंसर खराब था, इसलिए उसकी नमक की रीडिंग छोड़ी गई हैं।",
        "place": "यह पूरे अरब सागर क्षेत्र के लिए है, {place} के आसपास के लिए नहीं।",
        "no_year": "हमारे पास {years} का समुद्र का कोई डेटा नहीं है।",
        "pooled": "यहाँ {years} के साल मिलाकर एक ही औसत निकाला गया है।",
        "year": "साल",
        "floats": "तैरते यंत्र",
        "year_figure": "{year}: {value} (तैरते यंत्र: {f})",
        "yearly": "अरब सागर की सतह के पास {label}, साल-दर-साल: {figures}। सिर्फ़ इन आँकड़ों से लंबे समय का रुझान साबित नहीं होता।",
        "float_counts": "हर साल तैरते यंत्रों की संख्या अलग है, इसलिए सालों की तुलना सावधानी से करें।",
        "counted": "सिर्फ़ ये महीने गिने गए हैं: {parts}।",
        "no_data": "समुद्र का कोई डेटा लोड नहीं है।",
        "no_period": "हमारे पास अरब सागर का डेटा सिर्फ़ {start} से {end} तक का है।",
        "unsupported": (
            "समुद्र के लिए मैं गहराई के साथ प्रोफ़ाइल, समय के साथ बदलाव और फ्लोट की"
            " स्थिति दिखा सकता हूँ।"
        ),
    },
    "mr": {
        "temp_c": "पाण्याचे तापमान (°C)",
        "psal": "खारटपणा (एक किलो पाण्यात सुमारे इतके ग्रॅम मीठ)",
        "pressure": "खोली, मीटरमध्ये (अंदाजे)",
        "month": "महिना",
        "float": "फ्लोट WMO आयडी (शेवटच्या प्रोफाइलची तारीख)",
        "profiles": "प्रोफाइल",
        "lat": "शेवटचे अक्षांश (°N)",
        "lon": "शेवटचे रेखांश (°E)",
        "profile": "अरबी समुद्र, {period}: {label} पृष्ठभागाजवळ {first} आणि सुमारे {bottom} मीटर खाली {last} आहे. आधार: तरंगत्या यंत्रांच्या ({f}) {n} नोंदी.",
        "at_depth": "अरबी समुद्र, {period}: सुमारे {depth} मीटर खाली {label} {value} आहे. आधार: तरंगत्या यंत्रांच्या ({f}) {n} नोंदी.",
        "whole_profile": "येथे खोली अंदाजे आहे. आलेखात सर्व खोल्या आहेत.",
        "readings_end": "आमच्या नोंदी सुमारे 500 मीटरवर संपतात, म्हणून {end} मीटर किंवा खाली पोहोचणाऱ्या नोंदीचे सर्वात खोल मूल्य धरले आहे.",
        "no_depth": "{depth} मीटरची सरासरी नाही, म्हणून सर्व उपलब्ध खोल्या दाखवल्या आहेत.",
        "no_depth_here": "हे उत्तर {depth} मीटरसाठी नाही. एका खोलीसाठी, खोलीनुसार ते कसे बदलते ते विचारा.",
        "timeseries": "अरबी समुद्राच्या पृष्ठभागाजवळ, {period}: {label} {high_month} मध्ये सर्वाधिक ({high}) आणि {low_month} मध्ये सर्वात कमी ({low}) होते. आधार: तरंगत्या यंत्रांच्या ({f}) {n} नोंदी.",
        "float_map": "अरबी समुद्र, {period}: {f} तरंगत्या यंत्रांनी {n} नोंदी घेतल्या. तक्त्यात प्रत्येक यंत्राची शेवटची जागा आहे.",
        "latest": "कालावधी विचारला नाही, म्हणून उपलब्ध असलेले सर्वात नवे वर्ष {year} दाखवले आहे.",
        "partial": (
            "आमच्याकडे {start} ते {end} पर्यंतचा डेटा आहे. त्याबाहेरील तारखा धरलेल्या नाहीत."
        ),
        "offshore": "या नोंदी किनाऱ्यापासून दूरच्या समुद्राच्या आहेत आणि भूजलाबद्दल काही सांगत नाहीत.",
        "mixed": "ही अनेक ठिकाणे आणि महिन्यांची सरासरी आहे.",
        "empty_months": "ज्या महिन्यांत प्रोफाइल नाही ते रिकामे ठेवले आहेत.",
        "bad_salinity": "एका यंत्राचा ({wmo}) मीठ मोजणारा सेन्सर सदोष होता, म्हणून त्याच्या त्या नोंदी वगळल्या आहेत.",
        "place": "हे संपूर्ण अरबी समुद्र क्षेत्रासाठी आहे, {place} जवळच्या भागासाठी नाही.",
        "no_year": "आमच्याकडे {years} साठी समुद्राचा कोणताही डेटा नाही.",
        "pooled": "येथे {years} ही वर्षे एकत्र करून एकच सरासरी काढली आहे.",
        "year": "वर्ष",
        "floats": "तरंगती यंत्रे",
        "year_figure": "{year}: {value} (तरंगती यंत्रे: {f})",
        "yearly": "अरबी समुद्राच्या पृष्ठभागाजवळ {label}, वर्षानुसार: {figures}. केवळ या आकड्यांवरून दीर्घकालीन कल सिद्ध होत नाही.",
        "float_counts": "दरवर्षी तरंगत्या यंत्रांची संख्या वेगळी आहे, म्हणून वर्षांची तुलना जपून करा.",
        "counted": "फक्त हे महिने धरले आहेत: {parts}.",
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
