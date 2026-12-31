"""The sentences of an estimate. Code fills every figure.

The Hindi and Marathi were written with an AI tool. A speaker must check them.
"""


def _t(en: str, hi: str, mr: str) -> dict[str, str]:
    return {"en": en, "hi": hi, "mr": mr}


TEXT = {
    "water": _t(
        "{place}: our estimate for October 2027 is that water will be about {value} "
        "metres below the ground, likely between {low} and {high} metres. This is an "
        "estimate, not a measurement.",
        "{place}: अक्टूबर 2027 के लिए हमारा अनुमान है कि पानी ज़मीन से लगभग {value} मीटर "
        "नीचे होगा, संभवतः {low} से {high} मीटर के बीच। यह अनुमान है, माप नहीं।",
        "{place}: ऑक्टोबर 2027 साठी आमचा अंदाज आहे की पाणी जमिनीखाली सुमारे {value} "
        "मीटरवर असेल, बहुधा {low} ते {high} मीटरदरम्यान. हा अंदाज आहे, मोजमाप नाही.",
    ),
    "water_tested": _t(
        "In past tests on Maharashtra districts, estimates made {ahead} years ahead "
        "were wrong by {miss} metres on average. Just repeating the last reading was "
        "wrong by {naive} metres, so this is only a little better than that simple "
        "guess. The measured depth fell inside the likely range {inside} times in 100.",
        "महाराष्ट्र के ज़िलों पर पुरानी जाँच में, {ahead} साल पहले लगाए गए अनुमान औसतन "
        "{miss} मीटर ग़लत रहे। सिर्फ़ पिछली रीडिंग दोहराने पर ग़लती {naive} मीटर थी, "
        "इसलिए यह उस सीधे अंदाज़े से थोड़ा ही बेहतर है। मापी गई गहराई 100 में से "
        "{inside} बार इस दायरे के अंदर रही।",
        "महाराष्ट्रातील जिल्ह्यांवरील जुन्या चाचण्यांत, {ahead} वर्षे आधी केलेले अंदाज "
        "सरासरी {miss} मीटरने चुकले. फक्त शेवटची नोंद पुन्हा सांगितली तर चूक {naive} "
        "मीटर होती, म्हणून हा अंदाज त्या साध्या अटकळीपेक्षा थोडाच चांगला आहे. मोजलेली "
        "खोली 100 पैकी {inside} वेळा या मर्यादेत आली.",
    ),
    "water_basis": _t(
        "Each well's September and October readings of the last 10 years were "
        "averaged, and this is the middle value of {used} dug wells measured by hand. The "
        "newest reading used is from {to}. These are not the sensors used for today's "
        "water level, which usually read much deeper, so do not compare the two.",
        "हर कुएँ की पिछले 10 साल की सितंबर और अक्टूबर की रीडिंग का औसत लिया गया, और यह "
        "हाथ से मापे गए {used} खुले कुओं का बीच वाला मान है। इसमें सबसे नई रीडिंग {to} की है। "
        "आज के जलस्तर के लिए इस्तेमाल होने वाले सेंसर इससे अलग हैं और आमतौर पर पानी काफ़ी गहरा बताते हैं, इसलिए दोनों की तुलना न करें।",
        "प्रत्येक विहिरीच्या मागील 10 वर्षांच्या सप्टेंबर आणि ऑक्टोबरच्या नोंदींची सरासरी "
        "घेतली आहे, आणि हे हाताने मोजलेल्या {used} उघड्या विहिरींचे मधले मूल्य आहे. यातील सर्वात "
        "नवी नोंद {to} ची आहे. आजच्या पाणी पातळीसाठी वापरले जाणारे सेन्सर यापेक्षा वेगळे "
        "आहेत आणि साधारणपणे पाणी बरेच खोल दाखवतात, म्हणून दोन्हींची तुलना करू नका.",
    ),
    "sea": _t(
        "Arabian Sea surface: our estimate for January 2027 is about {value} °C on "
        "average for the month, likely between {low} and {high} °C. This is an "
        "estimate, not a measurement.",
        "अरब सागर की सतह: जनवरी 2027 के लिए हमारा अनुमान महीने का औसत लगभग {value} °C "
        "है, संभवतः {low} से {high} °C के बीच। यह अनुमान है, माप नहीं।",
        "अरबी समुद्राचा पृष्ठभाग: जानेवारी 2027 साठी आमचा अंदाज महिन्याची सरासरी सुमारे "
        "{value} °C आहे, बहुधा {low} ते {high} °C दरम्यान. हा अंदाज आहे, मोजमाप नाही.",
    ),
    "sea_tested": _t(
        "In past tests, estimates made one month ahead were wrong by {miss} °C on "
        "average. Just repeating the same month a year earlier was wrong by {naive} "
        "°C. The measured value fell inside the likely range {inside} times in 100.",
        "पुरानी जाँच में, एक महीना पहले लगाए गए अनुमान औसतन {miss} °C ग़लत रहे। सिर्फ़ "
        "पिछले साल के उसी महीने का आँकड़ा दोहराने पर ग़लती {naive} °C थी। मापा गया "
        "तापमान 100 में से {inside} बार इस दायरे के अंदर रहा।",
        "जुन्या चाचण्यांत, एक महिना आधी केलेले अंदाज सरासरी {miss} °C ने चुकले. फक्त "
        "मागील वर्षीच्या त्याच महिन्याचा आकडा पुन्हा सांगितला तर चूक {naive} °C होती. "
        "मोजलेले तापमान 100 पैकी {inside} वेळा या मर्यादेत आले.",
    ),
    "sea_basis": _t(
        "It uses Argo float readings from the top 10 metres of the sea, up to {to}. "
        "{used} floats reported in the latest month used.",
        "इसमें समुद्र के ऊपरी 10 मीटर की Argo फ़्लोट रीडिंग ली गई हैं, {to} तक की। "
        "आख़िरी महीने में {used} फ़्लोट ने रीडिंग दी।",
        "यासाठी समुद्राच्या वरच्या 10 मीटरमधील Argo फ्लोटच्या नोंदी घेतल्या आहेत, {to} "
        "पर्यंतच्या. शेवटच्या महिन्यात {used} फ्लोटने नोंदी दिल्या.",
    ),
    "own_well": _t(
        "This is a figure for a district. Your own well may differ.",
        "यह पूरे ज़िले का आँकड़ा है। आपका कुआँ अलग हो सकता है।",
        "हा जिल्ह्याचा आकडा आहे. तुमची विहीर वेगळी असू शकते.",
    ),
    "district_only": _t(
        "Estimates are made for districts, so this is for {district} district.",
        "अनुमान ज़िले के स्तर पर लगाए जाते हैं, इसलिए यह {district} ज़िले का है।",
        "अंदाज जिल्हा पातळीवर केले जातात, म्हणून हा {district} जिल्ह्याचा आहे.",
    ),
    "none": _t(
        "We do not have enough past well readings to estimate for {place}.",
        "{place} का अनुमान लगाने के लिए कुओं की पर्याप्त पुरानी रीडिंग नहीं हैं।",
        "{place} साठी अंदाज करण्याइतक्या विहिरींच्या जुन्या नोंदी नाहीत.",
    ),
}
