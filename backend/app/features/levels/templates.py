"""The sentences of a water level answer. Code fills every figure.

The Hindi and Marathi were written with an AI tool. A speaker must check them.
"""


def _t(en: str, hi: str, mr: str) -> dict[str, str]:
    return {"en": en, "hi": hi, "mr": mr}


TEXT = {
    "now": _t(
        "{place}: water is about {depth} metres below the ground.",
        "{place}: पानी ज़मीन से लगभग {depth} मीटर नीचे है।",
        "{place}: पाणी जमिनीखाली सुमारे {depth} मीटरवर आहे.",
    ),
    "basis": _t(
        "Measured by {sensors} sensors. Last reading: {day}.",
        "{sensors} सेंसर से मापा गया। आख़िरी रीडिंग: {day}।",
        "{sensors} सेन्सरने मोजले. शेवटची नोंद: {day}.",
    ),
    "steady": _t(
        "Compared with May {year}, before the rains, it is about the same.",
        "बारिश से पहले, मई {year} की तुलना में लगभग उतना ही है।",
        "पावसाआधीच्या मे {year} महिन्याच्या तुलनेत जवळपास तेवढेच आहे.",
    ),
    "risen": _t(
        "Compared with May {year}, before the rains, the water is {metres} metres higher, "
        "so wells reach it more easily.",
        "बारिश से पहले, मई {year} की तुलना में पानी {metres} मीटर ऊपर आया है, इसलिए कुओं "
        "को आसानी से मिलता है।",
        "पावसाआधीच्या मे {year} महिन्याच्या तुलनेत पाणी {metres} मीटर वर आले आहे, त्यामुळे "
        "विहिरींना ते सहज मिळते.",
    ),
    "fallen": _t(
        "Compared with May {year}, before the rains, the water is {metres} metres deeper, "
        "so wells have to reach further down.",
        "बारिश से पहले, मई {year} की तुलना में पानी {metres} मीटर और नीचे गया है, इसलिए "
        "कुओं को ज़्यादा गहराई तक जाना पड़ता है।",
        "पावसाआधीच्या मे {year} महिन्याच्या तुलनेत पाणी {metres} मीटर खोल गेले आहे, त्यामुळे "
        "विहिरींना अधिक खोल जावे लागते.",
    ),
    "verdict": _t(
        "Water is nearest the surface in {near} and deepest in {far}.",
        "पानी {near} में सबसे ऊपर और {far} में सबसे गहरा है।",
        "पाणी {near} येथे सर्वात वर आणि {far} येथे सर्वात खोल आहे.",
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
        "These come from sensors in some wells, so your own well may differ. This is "
        "not the government's Safe or Critical rating.",
        "ये कुछ कुओं के सेंसर से हैं, इसलिए आपका कुआँ अलग हो सकता है। यह सरकार की "
        "सुरक्षित या गंभीर श्रेणी नहीं है।",
        "या काही विहिरींतील सेन्सरच्या नोंदी आहेत, म्हणून तुमची विहीर वेगळी असू शकते. "
        "ही सरकारची सुरक्षित किंवा गंभीर श्रेणी नाही.",
    ),
    "district_only": _t(
        "Sensor readings are summed up by district, so this is for {district} district.",
        "सेंसर रीडिंग ज़िले के स्तर पर दी जाती हैं, इसलिए यह {district} ज़िले का है।",
        "सेन्सर नोंदी जिल्हा पातळीवर दिल्या जातात, म्हणून हे {district} जिल्ह्याचे आहे.",
    ),
    "axis": _t(
        "How deep the water is, in metres (higher on the chart means more water)",
        "पानी कितना गहरा है, मीटर में (चार्ट में ऊपर यानी ज़्यादा पानी)",
        "पाणी किती खोल आहे, मीटरमध्ये (आलेखात वर म्हणजे जास्त पाणी)",
    ),
}
