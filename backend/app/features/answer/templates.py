"""Every sentence the answer can use. Code fills the slots; no model writes here.

The Hindi and Marathi were written with an AI tool. A team member who speaks each
language must check them before they are shown to anyone.
"""

CHECKED = ("en", "hi", "mr")


def output_language(language: str) -> str:
    """Languages without templates are answered in English."""
    return language if language in CHECKED else "en"


def _t(en: str, hi: str, mr: str) -> dict[str, str]:
    return {"en": en, "hi": hi, "mr": mr}


TEXTS: dict[str, dict[str, str]] = {
    # words
    "safe": _t("Safe", "सुरक्षित", "सुरक्षित"),
    "semi_critical": _t("Semi-critical", "अर्ध-गंभीर", "अंशतः शोषित"),
    "critical": _t("Critical", "गंभीर", "शोषित"),
    "over_exploited": _t("Over-exploited", "अति-दोहित", "अतिशोषित"),
    "saline": _t("Saline", "खारा", "क्षारयुक्त"),
    "volume_unit": _t("crore litres", "करोड़ लीटर", "कोटी लिटर"),
    "not_given": _t("not given", "दर्ज नहीं", "नोंद नाही"),
    "stage_pct": _t(
        "share of usable water pumped",
        "उपयोग लायक पानी का निकाला गया हिस्सा",
        "वापरण्यायोग्य पाण्यापैकी उपसलेला वाटा",
    ),
    "extract_total_ham": _t("water pumped out", "निकाला गया पानी", "उपसलेले पाणी"),
    "recharge_ham": _t("recharge", "पुनर्भरण", "पुनर्भरण"),
    "extractable_ham": _t("extractable water", "निकालने योग्य पानी", "उपसायोग्य पाणी"),
    "left_ham": _t(
        "usable water minus water pumped",
        "उपयोग लायक पानी घटाव निकाला गया पानी",
        "वापरण्यायोग्य पाणी वजा उपसलेले पाणी",
    ),
    "overdrawn": _t(
        "none, {value} more was pumped than is usable",
        "कुछ नहीं, उपयोग लायक से {value} अधिक निकाला गया",
        "काहीच नाही, वापरण्यायोग्यपेक्षा {value} जास्त उपसले",
    ),
    "left_meaning": _t(
        "This is one year's figure from the assessment: usable water minus water"
        " pumped. It is not water stored underground.",
        "यह आकलन के एक साल का आँकड़ा है: उपयोग लायक पानी घटाव निकाला गया पानी। यह ज़मीन के"
        " नीचे जमा पानी नहीं है।",
        "हा मूल्यांकनातील एका वर्षाचा आकडा आहे: वापरण्यायोग्य पाणी वजा उपसलेले पाणी. हे"
        " जमिनीखाली साठलेले पाणी नाही.",
    ),
    "extract_irrigation_ham": _t(
        "water pumped for irrigation",
        "सिंचाई के लिए निकाला गया पानी",
        "सिंचनासाठी उपसलेले पाणी",
    ),
    "extract_domestic_ham": _t(
        "water pumped for homes",
        "घरों के लिए निकाला गया पानी",
        "घरांसाठी उपसलेले पाणी",
    ),
    "extract_industrial_ham": _t(
        "water pumped for industry",
        "उद्योग के लिए निकाला गया पानी",
        "उद्योगासाठी उपसलेले पाणी",
    ),
    "irrigation": _t("irrigation", "सिंचाई", "सिंचन"),
    "domestic": _t("domestic", "घरेलू", "घरगुती"),
    "industrial": _t("industrial", "औद्योगिक", "औद्योगिक"),
    "talukas": _t("talukas", "तालुके", "तालुके"),
    "districts": _t("districts", "ज़िले", "जिल्हे"),
    "taluka": _t("Taluka", "तालुका", "तालुका"),
    "district": _t("District", "ज़िला", "जिल्हा"),
    "year": _t("Year", "वर्ष", "वर्ष"),
    "district_name": _t("{name} district", "{name} ज़िला", "{name} जिल्हा"),
    "period": _t("{year} assessment", "{year} आकलन", "{year} मूल्यांकन"),
    "category_column": _t("{year} category", "{year} श्रेणी", "{year} श्रेणी"),
    "stage_column": _t("{year} stage %", "{year} दोहन %", "{year} उपसा %"),
    "category": _t("Category", "श्रेणी", "श्रेणी"),
    # answers
    "latest": _t(
        "This is the latest assessment we hold.",
        "यह हमारे पास मौजूद सबसे नया आकलन है।",
        "हे आमच्याकडील सर्वात अलीकडचे मूल्यांकन आहे.",
    ),
    "value_stage": _t(
        "In the {year} assessment, {place} is {category}: {value} of the water that "
        "can be taken out in a year is pumped.",
        "{year} के आकलन में {place}: श्रेणी {category}। साल में निकाले जा सकने वाले "
        "पानी का {value} निकाला जाता है।",
        "{year} च्या मूल्यांकनात {place}: श्रेणी {category}. वर्षात उपसता येणाऱ्या "
        "पाण्यापैकी {value} उपसले जाते.",
    ),
    "value_stage_none": _t(
        "In the {year} assessment, stage of extraction for {place} is not computed."
        " Category: {category}.",
        "{year} के आकलन में {place} के लिए दोहन का स्तर नहीं निकाला गया। श्रेणी: {category}।",
        "{year} च्या मूल्यांकनात {place} साठी उपशाची पातळी काढलेली नाही. श्रेणी: {category}.",
    ),
    # The plain answer to "details of Satara". 1 hectare metre is exactly 1 crore
    # litres, so the report's figures are unchanged.
    "overview": _t(
        "{place}, {year} assessment: {category}\n{meaning}\n\n"
        "Groundwater in one year, in crore litres:\n"
        "• Added back by rain and other sources: {recharge}\n"
        "• Can be taken out: {extractable}\n"
        "• Actually pumped out: {pumped}\n"
        "    for farming: {irrigation}\n"
        "    for homes: {domestic}\n"
        "    for industry: {industrial}",
        "{place}, {year} का आकलन: {category}\n{meaning}\n\n"
        "एक साल का भूजल, करोड़ लीटर में:\n"
        "• बारिश और दूसरे स्रोतों से वापस भरा: {recharge}\n"
        "• निकाला जा सकता है: {extractable}\n"
        "• असल में निकाला गया: {pumped}\n"
        "    खेती के लिए: {irrigation}\n"
        "    घरों के लिए: {domestic}\n"
        "    उद्योग के लिए: {industrial}",
        "{place}, {year} चे मूल्यांकन: {category}\n{meaning}\n\n"
        "एका वर्षाचे भूजल, कोटी लिटरमध्ये:\n"
        "• पाऊस आणि इतर स्रोतांतून परत भरलेले: {recharge}\n"
        "• उपसता येणारे: {extractable}\n"
        "• प्रत्यक्षात उपसलेले: {pumped}\n"
        "    शेतीसाठी: {irrigation}\n"
        "    घरांसाठी: {domestic}\n"
        "    उद्योगासाठी: {industrial}",
    ),
    "lakh": _t("lakh", "लाख", "लाख"),
    "district_line": _t(
        "• {name}: {value} of every 100 litres ({category})",
        "• {name}: हर 100 लीटर में {value} ({category})",
        "• {name}: दर 100 लिटरमागे {value} ({category})",
    ),
    "state_report": _t(
        "Districts using the most of their water (least to spare):\n{most}\n\n"
        "Districts using the least (most to spare):\n{least}\n\n"
        "District by district: {safe} Safe, {semi_critical} Semi-critical, "
        "{critical} Critical, {over_exploited} Over-exploited.\n"
        "Some smaller areas are worse off: {t_over} talukas are Over-exploited and "
        "{t_critical} are Critical.",
        "सबसे ज़्यादा पानी निकालने वाले ज़िले (बचा पानी कम):\n{most}\n\n"
        "सबसे कम पानी निकालने वाले ज़िले (बचा पानी ज़्यादा):\n{least}\n\n"
        "ज़िलेवार: {safe} सुरक्षित, {semi_critical} अर्ध-गंभीर, {critical} गंभीर, "
        "{over_exploited} अति-दोहित।\n"
        "कुछ छोटे इलाक़ों की हालत ज़्यादा ख़राब है: {t_over} तालुका अति-दोहित और "
        "{t_critical} गंभीर हैं।",
        "सर्वात जास्त पाणी उपसणारे जिल्हे (शिल्लक कमी):\n{most}\n\n"
        "सर्वात कमी पाणी उपसणारे जिल्हे (शिल्लक जास्त):\n{least}\n\n"
        "जिल्हानिहाय: {safe} सुरक्षित, {semi_critical} अर्ध-गंभीर, {critical} गंभीर, "
        "{over_exploited} अति-शोषित.\n"
        "काही लहान भागांची स्थिती अधिक वाईट आहे: {t_over} तालुके अति-शोषित आणि "
        "{t_critical} गंभीर आहेत.",
    ),
    "of_100": _t(
        "Of every 100 litres that can be taken out in a year, {value} are pumped.",
        "साल में निकाले जा सकने वाले हर 100 लीटर में से {value} लीटर निकाले जाते हैं।",
        "वर्षात उपसता येणाऱ्या दर 100 लिटरपैकी {value} लिटर उपसले जातात.",
    ),
    "means_safe": _t(
        "Safe means there is still room.",
        "सुरक्षित का मतलब है कि अभी गुंजाइश बाकी है।",
        "सुरक्षित म्हणजे अजून वाव शिल्लक आहे.",
    ),
    "means_semi_critical": _t(
        "Semi-critical means use is getting high and needs watching.",
        "अर्ध-गंभीर का मतलब है कि उपयोग बढ़ रहा है और नज़र रखनी होगी।",
        "अर्ध-गंभीर म्हणजे वापर वाढत आहे आणि लक्ष ठेवणे गरजेचे आहे.",
    ),
    "means_critical": _t(
        "Critical means almost all the usable water is already being used.",
        "गंभीर का मतलब है कि लगभग सारा उपयोग लायक पानी निकाला जा रहा है।",
        "गंभीर म्हणजे वापरण्यायोग्य जवळपास सर्व पाणी उपसले जात आहे.",
    ),
    "means_over_exploited": _t(
        "Over-exploited means more is pumped than can be taken out in a year.",
        "अति-दोहित का मतलब है कि साल में निकाले जा सकने से ज़्यादा पानी निकल रहा है।",
        "अति-शोषित म्हणजे वर्षात उपसता येण्यापेक्षा जास्त पाणी उपसले जात आहे.",
    ),
    "value_volume": _t(
        "In the {year} assessment, {metric} for {place}: {value}.",
        "{year} के आकलन में {place} के लिए {metric}: {value}।",
        "{year} च्या मूल्यांकनात {place} साठी {metric}: {value}.",
    ),
    "compare": _t(
        "In the {year} assessment, {metric}: {items}.",
        "{year} के आकलन में {metric}: {items}।",
        "{year} च्या मूल्यांकनात {metric}: {items}.",
    ),
    "trend": _t(
        "{metric} by assessment year. {items}.",
        "आकलन वर्ष के अनुसार {metric}। {items}।",
        "मूल्यांकन वर्षानुसार {metric}. {items}.",
    ),
    "in_chart": _t(
        "Top {top} shown here. The chart has {shown}.",
        "यहाँ पहले {top} हैं। चार्ट में {shown} हैं।",
        "येथे पहिले {top} आहेत. आलेखात {shown} आहेत.",
    ),
    "rank_high": _t(
        "In the {year} assessment, {units} in {scope} by {metric}, highest first:"
        " {items}.",
        "{year} के आकलन में {scope} के {units}, {metric} के अनुसार, सबसे अधिक पहले: {items}।",
        "{year} च्या मूल्यांकनात {scope} मधील {units}, {metric} नुसार, सर्वाधिक आधी:"
        " {items}.",
    ),
    "rank_low": _t(
        "In the {year} assessment, {units} in {scope} by {metric}, lowest first:"
        " {items}.",
        "{year} के आकलन में {scope} के {units}, {metric} के अनुसार, सबसे कम पहले: {items}।",
        "{year} च्या मूल्यांकनात {scope} मधील {units}, {metric} नुसार, सर्वात कमी आधी:"
        " {items}.",
    ),
    "category_list": _t(
        "In the {year} assessment, {count} of {total} {units} in {scope} are"
        " {category}: {items}.",
        "{year} के आकलन में {scope} के {total} में से {count} {units} {category} हैं: {items}।",
        "{year} च्या मूल्यांकनात {scope} मधील {total} पैकी {count} {units} {category}"
        " आहेत: {items}.",
    ),
    "category_none": _t(
        "In the {year} assessment, none of the {total} {units} in {scope} are"
        " {category}.",
        "{year} के आकलन में {scope} के {total} {units} में से कोई भी {category} नहीं है।",
        "{year} च्या मूल्यांकनात {scope} मधील {total} {units} पैकी एकही {category} नाही.",
    ),
    "category_counts": _t(
        "In the {year} assessment, {units} in {scope} by category, {total} in all:"
        " {items}.",
        "{year} के आकलन में {scope} के {units} श्रेणी के अनुसार, कुल {total}: {items}।",
        "{year} च्या मूल्यांकनात {scope} मधील {units} श्रेणीनुसार, एकूण {total}: {items}.",
    ),
    "sector": _t(
        "In the {year} assessment, water pumped out in {place}: {items}. Total {total}.",
        "{year} के आकलन में {place} में निकाला गया पानी: {items}। कुल {total}।",
        "{year} च्या मूल्यांकनात {place} मधील उपसलेले पाणी: {items}. एकूण {total}.",
    ),
    "change": _t(
        "Between the {first} and {last} assessments, {count} of {total} talukas in"
        " {scope} changed category: {items}.",
        "{first} और {last} के आकलन के बीच {scope} के {total} में से {count} तालुकों की"
        " श्रेणी बदली: {items}।",
        "{first} आणि {last} च्या मूल्यांकनांमध्ये {scope} मधील {total} पैकी {count}"
        " तालुक्यांची श्रेणी बदलली: {items}.",
    ),
    "change_none": _t(
        "Between the {first} and {last} assessments, none of the {total} talukas"
        " compared in {scope} changed to a different category.",
        "{first} और {last} के आकलन के बीच {scope} के {total} तालुकों में से किसी की"
        " श्रेणी नहीं बदली।",
        "{first} आणि {last} च्या मूल्यांकनांमध्ये {scope} मधील {total} तालुक्यांपैकी"
        " कोणाचीही श्रेणी बदलली नाही.",
    ),
    "change_in": _t(
        "Between the {first} and {last} assessments, {count} of {total} talukas in"
        " {scope} moved into or out of {category}: {items}.",
        "{first} और {last} के आकलन के बीच {scope} के {total} में से {count} तालुके"
        " {category} श्रेणी में आए या उससे निकले: {items}।",
        "{first} आणि {last} च्या मूल्यांकनांमध्ये {scope} मधील {total} पैकी {count}"
        " तालुके {category} श्रेणीत आले किंवा तिच्यातून बाहेर पडले: {items}.",
    ),
    "change_in_none": _t(
        "Between the {first} and {last} assessments, none of the {total} talukas"
        " compared in {scope} moved into or out of {category}. Talukas that changed"
        " category in any way: {every}.",
        "{first} और {last} के आकलन के बीच {scope} के {total} तालुकों में से कोई भी"
        " {category} श्रेणी में नहीं आया और न उससे निकला। किसी भी तरह श्रेणी बदलने वाले"
        " तालुके: {every}।",
        "{first} आणि {last} च्या मूल्यांकनांमध्ये {scope} मधील {total} तालुक्यांपैकी एकही"
        " {category} श्रेणीत आला नाही किंवा तिच्यातून बाहेर पडला नाही. कोणत्याही प्रकारे"
        " श्रेणी बदललेले तालुके: {every}.",
    ),
    "coverage": _t(
        "We hold groundwater assessments for {scope}. Talukas per year: {items}.",
        "हमारे पास {scope} के भूजल आकलन हैं। हर वर्ष के तालुके: {items}।",
        "आमच्याकडे {scope} ची भूजल मूल्यांकने आहेत. वर्षानुसार तालुके: {items}.",
    ),
    # refusals
    "no_data": _t(
        "We have no figures for that place and year. Assessments held: {years}.",
        "उस जगह और वर्ष के आँकड़े हमारे पास नहीं हैं। उपलब्ध आकलन: {years}।",
        "त्या ठिकाणाचे आणि वर्षाचे आकडे आमच्याकडे नाहीत. उपलब्ध मूल्यांकने: {years}.",
    ),
    "unsupported": _t(
        "I cannot answer that kind of question yet.",
        "मैं अभी इस तरह के सवाल का जवाब नहीं दे सकता।",
        "मी अजून अशा प्रकारच्या प्रश्नाचे उत्तर देऊ शकत नाही.",
    ),
    "ocean_missing": _t(
        "The ocean data is not loaded.",
        "समुद्री डेटा लोड नहीं है।",
        "सागरी माहिती लोड केलेली नाही.",
    ),
    # warnings
    "not_printed": _t(
        "The {year} report gives no {metric} figures. Years that do: {years}.",
        "{year} की रिपोर्ट में {metric} के आँकड़े नहीं हैं। जिन वर्षों में हैं: {years}।",
        "{year} च्या अहवालात {metric} चे आकडे नाहीत. ज्या वर्षांत आहेत: {years}.",
    ),
    "no_rows": _t(
        "{place}: no figures for {years}, so not shown for that time.",
        "{place}: {years} के आँकड़े नहीं हैं, इसलिए उस समय के लिए नहीं दिखाया गया।",
        "{place}: {years} चे आकडे नाहीत, म्हणून त्या काळासाठी दाखवलेले नाही.",
    ),
    "one_year": _t(
        "You named {years}. This list is for {year} only.",
        "आपने {years} पूछा। यह सूची केवल {year} की है।",
        "तुम्ही {years} विचारले. ही यादी फक्त {year} ची आहे.",
    ),
    "chart_year": _t(
        "The chart shows {year} only.",
        "चार्ट केवल {year} का है।",
        "आलेख फक्त {year} चा आहे.",
    ),
    "mixed_compare": _t(
        "{names}: assessed as {kinds}, others as {usual}, so not directly comparable.",
        "{names}: आकलन इकाई {kinds} है, बाकी की {usual}, इसलिए सीधी तुलना नहीं हो सकती।",
        "{names}: मूल्यांकन एकक {kinds} आहे, इतरांचे {usual}, म्हणून थेट तुलना करता येत नाही.",
    ),
    "mixed_years": _t(
        "{place}: the kinds of unit assessed changed between years, so the years are"
        " not directly comparable.",
        "{place}: वर्षों के बीच आकलन इकाई का प्रकार बदला, इसलिए वर्षों की सीधी तुलना नहीं हो"
        " सकती।",
        "{place}: वर्षांदरम्यान मूल्यांकन एककांचा प्रकार बदलला, म्हणून वर्षांची थेट तुलना करता"
        " येत नाही.",
    ),
    "watershed": _t(
        "Maharashtra assesses by watershed and divides the result among talukas.",
        "महाराष्ट्र जलग्रहण क्षेत्र के हिसाब से आकलन करके नतीजा तालुकों में बाँटता है।",
        "महाराष्ट्र पाणलोट क्षेत्रानुसार मूल्यांकन करून निकाल तालुक्यांमध्ये विभागतो.",
    ),
    "left_out": _t(
        "{names}: not compared, because assessed as {kinds}, not as {kept}.",
        "{names}: तुलना में शामिल नहीं, क्योंकि आकलन इकाई {kinds} है, {kept} नहीं।",
        "{names}: तुलनेत घेतलेले नाही, कारण मूल्यांकन एकक {kinds} आहे, {kept} नाही.",
    ),
    "mixed_count": _t(
        "Counts include units assessed in different ways, as the state report does.",
        "गिनती में अलग-अलग तरीके से आँकी गई इकाइयाँ शामिल हैं, राज्य रिपोर्ट की तरह।",
        "मोजणीत वेगवेगळ्या पद्धतीने मूल्यांकन केलेली एकके आहेत, राज्य अहवालाप्रमाणे.",
    ),
    "years_left_out": _t(
        "{place}: {years} not compared, because it was assessed on a different unit.",
        "{place}: {years} की तुलना नहीं, क्योंकि आकलन इकाई अलग थी।",
        "{place}: {years} ची तुलना नाही, कारण मूल्यांकन एकक वेगळे होते.",
    ),
    "mixed_total": _t(
        "Totals include units assessed in different ways, as the state report does.",
        "कुल योग में अलग-अलग तरीके से आँकी गई इकाइयाँ शामिल हैं, राज्य रिपोर्ट की तरह।",
        "एकूण बेरजेत वेगवेगळ्या पद्धतीने मूल्यांकन केलेली एकके आहेत, राज्य अहवालाप्रमाणे.",
    ),
    "computed": _t(
        "District and state figures are worked out from the sums of their talukas.",
        "ज़िले और राज्य के आँकड़े तालुकों के योग से निकाले गए हैं।",
        "जिल्हा आणि राज्याचे आकडे तालुक्यांच्या बेरजेवरून काढले आहेत.",
    ),
    "missing_in_sum": _t(
        "Some talukas have no value, so a total leaves them out.",
        "कुछ तालुकों का मान दर्ज नहीं है, इसलिए योग में वे शामिल नहीं हैं।",
        "काही तालुक्यांचे मूल्य नोंदलेले नाही, त्यामुळे बेरजेत ते नाहीत.",
    ),
    "not_ranked": _t(
        "Not ranked, because the value is not given: {names}.",
        "मान दर्ज न होने से क्रम में नहीं: {names}।",
        "मूल्य नसल्यामुळे क्रमवारीत नाही: {names}.",
    ),
    "truncated": _t(
        "Showing {shown} of {total}.",
        "{total} में से {shown} दिखाए गए हैं।",
        "{total} पैकी {shown} दाखवले आहेत.",
    ),
    "boundaries": _t(
        "Units can be redrawn between years, so read changes with care.",
        "वर्षों के बीच इकाइयों की सीमा बदल सकती है, इसलिए बदलाव सावधानी से पढ़ें।",
        "वर्षांदरम्यान एककांच्या सीमा बदलू शकतात, म्हणून बदल काळजीपूर्वक वाचा.",
    ),
    "change_meaning": _t(
        "A changed category does not by itself mean the water improved or worsened.",
        "श्रेणी बदलने का अर्थ अपने आप पानी का सुधरना या बिगड़ना नहीं है।",
        "श्रेणी बदलली म्हणजे पाणी सुधारले किंवा बिघडले असे आपोआप होत नाही.",
    ),
    "change_left_out": _t(
        "{count} talukas were not compared: missing in one year, no category, or"
        " assessed on a different unit.",
        "{count} तालुकों की तुलना नहीं हुई: किसी वर्ष में नहीं, श्रेणी नहीं, या आकलन इकाई अलग।",
        "{count} तालुक्यांची तुलना नाही: एखाद्या वर्षात नाही, श्रेणी नाही, किंवा"
        " मूल्यांकन एकक वेगळे.",
    ),
}


def say(key: str, language: str, **values: object) -> str:
    return TEXTS[key][output_language(language)].format(**values)


def number(value: float | None, language: str, unit: str, spec: str) -> str:
    """A missing number is said in words. It is never shown as 0."""
    return say("not_given", language) if value is None else f"{value:{spec}}{unit}"


def percent(value: float | None, language: str) -> str:
    return number(value, language, "%", ".2f")


def hectare_metres(value: float | None, language: str) -> str:
    unit = say("volume_unit", language)
    return number(value, language, f" {unit}", ",.2f")
