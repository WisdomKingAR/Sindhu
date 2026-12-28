"""The sentences of a water level answer. Code fills every figure.

The Hindi and Marathi were written with an AI tool. A speaker must check them.
"""


def _t(en: str, hi: str, mr: str) -> dict[str, str]:
    return {"en": en, "hi": hi, "mr": mr}


TEXT = {
    "now": _t(
        "{place}: groundwater is about {depth} metres below the ground (middle value "
        "of {sensors} sensors, readings up to {day}).",
        "{place}: भूजल ज़मीन से लगभग {depth} मीटर नीचे है ({sensors} सेंसर का बीच का "
        "मान, {day} तक की रीडिंग)।",
        "{place}: भूजल जमिनीखाली सुमारे {depth} मीटरवर आहे ({sensors} सेन्सरचे मधले "
        "मूल्य, {day} पर्यंतची नोंद).",
    ),
    "steady": _t(
        "Since May, before the monsoon, the level has hardly changed on the whole "
        "({sensors} of the same sensors).",
        "मानसून से पहले, मई के बाद से स्तर में कुल मिलाकर खास बदलाव नहीं है (वही {sensors} सेंसर)।",
        "पावसाळ्यापूर्वीच्या मे महिन्यापासून पातळीत एकूण फारसा बदल नाही (तेच {sensors} सेन्सर).",
    ),
    "risen": _t(
        "Since May, before the monsoon, the water has come up by about {metres} m "
        "({sensors} of the same sensors).",
        "मानसून से पहले, मई के बाद से पानी लगभग {metres} मीटर ऊपर आया है (वही "
        "{sensors} सेंसर)।",
        "पावसाळ्यापूर्वीच्या मे महिन्यापासून पाणी सुमारे {metres} मीटर वर आले आहे (तेच "
        "{sensors} सेन्सर).",
    ),
    "fallen": _t(
        "Since May, before the monsoon, the water has gone down by about {metres} m "
        "({sensors} of the same sensors).",
        "मानसून से पहले, मई के बाद से पानी लगभग {metres} मीटर नीचे गया है (वही "
        "{sensors} सेंसर)।",
        "पावसाळ्यापूर्वीच्या मे महिन्यापासून पाणी सुमारे {metres} मीटर खाली गेले आहे "
        "(तेच {sensors} सेन्सर).",
    ),
    "none": _t(
        "We do not have enough recent sensor readings for {place}.",
        "{place} के लिए पर्याप्त नई सेंसर रीडिंग नहीं हैं।",
        "{place} साठी पुरेशा नव्या सेन्सर नोंदी नाहीत.",
    ),
    "only_year": _t(
        "Sensor readings are held for {year} only.",
        "सेंसर रीडिंग केवल {year} की उपलब्ध हैं।",
        "सेन्सर नोंदी फक्त {year} च्या उपलब्ध आहेत.",
    ),
    "not_official": _t(
        "These are sensor readings, not the official assessment. Each sensor sits in "
        "one well, so your own well may differ.",
        "ये सेंसर की रीडिंग हैं, आधिकारिक आकलन नहीं। हर सेंसर एक ही कुएँ में होता है, "
        "इसलिए आपका कुआँ अलग हो सकता है।",
        "ह्या सेन्सरच्या नोंदी आहेत, अधिकृत मूल्यांकन नाही. प्रत्येक सेन्सर एकाच विहिरीत "
        "असतो, म्हणून तुमची विहीर वेगळी असू शकते.",
    ),
    "district_only": _t(
        "Sensor readings are summed up by district, so this is for {district} district.",
        "सेंसर रीडिंग ज़िले के स्तर पर दी जाती हैं, इसलिए यह {district} ज़िले का है।",
        "सेन्सर नोंदी जिल्हा पातळीवर दिल्या जातात, म्हणून हे {district} जिल्ह्याचे आहे.",
    ),
    "axis": _t(
        "metres below ground (weekly middle value)",
        "ज़मीन से नीचे मीटर (साप्ताहिक)",
        "जमिनीखाली मीटर (साप्ताहिक)",
    ),
}
