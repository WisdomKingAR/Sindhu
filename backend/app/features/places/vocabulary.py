"""Ordinary words of our questions, so that what is left over may be a place name.

This is a plain list, not a language model. A word that is missing here can make us
ask about it as if it were a place. That is the safe mistake: the other one is to
answer for the whole state while the user named a town we do not know.
An entry ending in * matches every word that starts with it. Devanagari entries
always do, because the endings change (पाणी, पाण्याचा).
"""

import re

from app.features.places.matcher import key
from app.features.places.roman import is_devanagari


def word_list(text: str) -> list[str]:
    """Word lists are written as plain text, with | between names of several words."""
    return text.split("|") if "|" in text else text.split()


ENGLISH = """
a about above according across actual* after again against all allow* almost also
although always am among amount* an and annual* another answer* any app are area* around
as ask* assess* at availab* average* aware away back* bad balance* bar bars basin* basis
be became become* been before began behind being below best better between big* biggest
both bottom but by calculat* came can cannot categor* cause* central chang* chart*
check* city class* clear* close* coast coastal cold colder coldest collect* column* come
compar* complete* consum* contain* correct* could count* critical* crop* cubic current*
cycle* danger* data date* day* decade* declin* decreas* deep* deplet* depth* describe
detail* descend* ascend* develop* did differ* display do does domestic* done down draft
drawn drink* drop* drought* dry* due during each earlier early east* easy either else
end* enough entire* equal* estimat* etc even ever every* example* exceed* exist*
explain* explore* exploit* extent extract* extreme* fact* fair* fall* far farm* fast*
fell few* figure* final* find fine first float* follow* food for form former found from
full fully further gave general* get* give* given go goes going good got government*
graph* great* green ground* group* grow* had half happen* hard hardly has have having
health* heat* held hello help* here hey hi high* highest hold* home* hot* household* how
however human* i identif* if important* improve* in include* increas* index* india*
indian industr* info* inside instead into irrigat* is isn issue* it its itself just keep
kind* know* known label* lac lacs land* large* last late later latest lead* least left
less let level* like limit* line* list* litre* little live* local* long* look* lot* low*
lowest made main* major make* man* many map* mark* maximum may me mean* measure* metre*
meter* method* middle million* min minimal minimum mine minor mode* monsoon* month* more
most move* much must my name* narrow* national* natural* near* need* net never new next
nice no non none normal* north* not note now number* occur* ocean* of off offici* often
ok okay old older on once one ones online only open* or order* other* our out output
over overall overexploit* own part* past pattern* people per percent* period* permit*
phase* place* plan* please plot* point* poor* popul* position* possible present*
pressure* previous* print problem* profile* provid* public* publish* pump* put quality
quantit* quarter* question* quick* rain* range* rank* rate* rather ratio* reach* read*
real* reason* recent* recharg* record* red reduc* region* relat* remain* report*
require* reserve* resource* respect* rest result* right rise rising rose risk* river*
rural* row* safe* saline* salin* salt salty same sampl* say* scale* sea* season* second
see* seem* sector* semi* sensor* separate* serious* series set* sever* share* shift*
short* should show* side significan* similar* simple* since situation* size* small* so
soil* some something sort* source* south* split* stage* start* state* statistic* stats
status still stop* stress* sub such sum* summar* summer* suppl* sure surface* surplus
survey* sustain* system* table* take* taken tell* temp* temperature* ten than thank*
that the their them then there these they thing* think third this those though three
through till time* to today together told too took top total* toward* town* track*
trend* true try turn* two type* under understand* uniform* unit* unsafe until up update*
upper urban* usage use* using usual* value* variat* vary* very via view* village*
volume* vs want* warm* warn* was water* watershed* way* we weak* well* went were west*
wet* what* when* where* whether which while who whole whom whose why wide* will winter*
with within without word* work* world* worry* worse* worst would wrong year* yes
yesterday yet you your zero zone* and/or versus agricultur* sugar* cotton* wheat* rice*
onion* grape* soybean* factor* compan* school* hospital* office* officer* farmer*
student* teacher* minister* scheme* project* dam dams canal* lake* tank* pond ponds
borewell* tubewell* january february march april june july august september october
november december jan feb mar apr jun jul aug sep sept oct nov dec bcm ham hectare* mcm
dbar celsius psu pss kelvin degree* argo ingres cgwb gsda gec wmo pdf csv api ai arabian
bay bengal english hindi marathi konkani gujarati kannada malayalam
"""

# Hindi and Marathi typed in Latin letters.
ROMAN = """
hai hain ho hoga hota hoti hote hua hui hue tha thi the tak sirf bas bhi hi to toh na
nahi nahin nahit nako ka ke ki ko kya kyu kyun kyon kab kahan kaha kaise kaisa kaisi
kaun kaunsa kaunsi kaunse kis kise kiska kiski kiske kisme kin kitn kitna kitni kitne
kitna itna jitna jo jis jab sab sabse sabhi sabh har aur ya lekin par pe per me mein
main mai mera meri mere hum hume humein tum tumhe aap* apna apne apni yah yeh ye vah voh
woh wo wahan yahan is us in un ek do teen char paanch das kam zyada jyada zyaada adhik
jast jasta kami bahut khup thoda accha achha theek thik surakshit* asurakshit* gambhir*
khatr* khatarnak pani paani panya* bhujal jalstar bhoojal* bhumigat* jal* jameen*
zameen* jamin* star* satah* dohan* upsa* upas* upyog* istemal* vapar* waapar* vapr*
nikal* nikas* punarbharan* recharj* kheti* sheti* kisan* shetkari* sinchai* sinchan*
gharelu gharguti* udyog* audyogik* taluk* tehsil* jil* zil* rajya rajyat rajyatil
rajyachi gaon gav gaav gavat gavatil gaavat shahar shahr shaharat bata* batao bataiye
dikha* dikhao dijiye dena de dya sang sanga sangaa dakhav* dakhva* yadi suchi tulna*
tulana* badal badalla badalli badalle badla badli badh badha badhi badhe badhta badhla
ghat ghata ghati ghate ghatla ghatle vadh vadhla vadhli vadhle vadhat kaay kay kiti
kuthe kuthla kuthlya kuthli kuthale konat konatya konatyaa konti konta konte kasa kashi
kase kadhi aahe ahe aahet ahet aahes hota hoti hote hotya zala zali zale jhala ani aani
va kinva pan pun madhe madhye madhil madhl* madhle cha chi che chya la ne ni sathi
saathi mazya maz* majh* tya ya hya te ti to tyat sarv* sarvat sarvadhik saglya sagle
saal sal varsh varsha varshat varshi mahina* mahin* pichhl* pichl* gelya gela gele geli
nav navi navin naveen naya nayi purana juna juni june junya samudr* sagar sagarat arab
arabi arbi taapman tapman* garam thand thanda thandi namak* kshar* lavan* khol kholi
kholivar gehra gehrai gahra gahrai khari thik* ahet* pahij* chahiye chahie sakta sakte
sakti raha rahi rahe gaya gayi gaye kiya kiye kar kare karo karna karen kara karto karte
karun krupaya kripya namaskar namaste mala mujhe mujhko amhala aamhala amch* aamch*
tumch* apl* aapl* sthiti paristhiti shreni* warga pramaan praman* pratishat* takke takk*
karan kamit kimaan kiman nyuntam nimn* pahile pahil* pehl* pahl* shevat* aata ab abhi
pasun paryant kon kona koni konas wala wale wali valya vali vale vala dono donhi tinhi
tinon baki itar
"""

DEVANAGARI = """
इतक ऐस धोक धोका जहाँ जहां जिथ तिथ तेथ येथ है हैं हो होगा होता होती होते हुआ हुई हुए था थी थे तक सिर्फ सिर्फ़ केवल बस भी ही तो न नहीं नाही
नाहीत का के की को क्या क्यों कब कहाँ कहां कैसे कैसा कैसी कौन किस किन किसका किसकी कितन इतन जितन जो
जिस जिन जब तब सब सभी हर और या लेकिन पर मगर में मे से ने मैं मेर मुझ हम तुम आप अपन यह ये वह वो वे
वहाँ वहां यहाँ यहां इस इन उस उन एक दो तीन चार पाँच पांच छह सात आठ नौ दस बीस कम ज़्याद ज्याद अधिक
सर्वाधिक सबसे बहुत खूप थोड अच्छ ठीक सुरक्षित असुरक्षित गंभीर खतर ख़तर संकट चिंताजनक क्रिटिकल सेफ
पानी पाणी पाण्य भूजल भू भूमिगत भूगर्भ जल जमीन ज़मीन जमिन स्तर सतह सतही पातळी पातळ दोहन दोहित अति अर्ध
अंशतः शोषित शोषण अतिशोषित उपस उपश उपयोग उपयुक्त उपयोज्य इस्तेमाल वापर निकाल निकास निकासी पुनर्भरण
रिचार्ज स्टेज डेटा डाटा आँकड़ आंकड़ आकड आकडे माहिती जानकारी खेती शेती शेतकरी शेतकऱ्य किसान सिंचाई
सिंचन घरेलू घरगुती उद्योग औद्योगिक कृषि फसल पीक पिक
तालुक तहसील तहसिल जिल ज़िल जिल्ह ब्लॉक राज्य गाँव गांव गाव शहर ग्रामीण क्षेत्र भाग इलाक विभाग परिसर
प्रदेश देश भारत विहिर कुएँ कुएं कुआँ कुँ बोरवेल
बताओ बताइए बताएँ बताएं बता दिखा दीजिए दीजिये देना दें दे दो द्या सांग दाखव यादी सूची तुलन तुलना
तुलनेत बदल बदली घट घटा बढ़ बढ वाढ घसर कमी जास्त वाढल झाल झाली झाले काय किती कुठ कुठे कोण कोणत कोणते
कस कसा कशी कसे केव्हा कधी आहे आहेत आहोत होत होता होती होते होत्या असल असलेल अस असे असणार आणि व
किंवा पण मध्ये मधील मधे मधला मधली मधले तील चा ची चे च्या ला नी साठी साठ माझ माझ्य आमच तुमच आपल त्य
त्यात ह्या या हा ही हे तो ती ते सर्व सर्वात सगळ सगळ्य संपूर्ण पूर्ण पूरे पूर इतर बाकी दुसर अन्य अलग
साल वर्ष महिन महीन माह महिन्य पिछल गेल्य गेल मागील नव नया नई नए पुरान जुन ताज नवीन हाल आज आता अब
अभी समुद्र सागर अरब अरबी बंगाल खाड़ी उपसागर तापमान गरम गर्म थंड ठंड नमक क्षार लवण खार खोल गहर गहराई
दाब दबाव आर्गो फ्लोट तैर तरंग यंत्र उपकरण नोंद पाठव प्रोफ़ाइल प्रोफाइल पृष्ठभाग किनार तट
चाहिए चाहिये पाहिजे सक शक रहा रही रहे गया गई गए किया किए कर करो करना करें करा करत करते करून केल
केली केले कृपया कृपय नमस्कार नमस्ते मला आम्हाला स्थिति स्थिती परिस्थिति परिस्थिती हालत श्रेणी
श्रेणि वर्ग प्रमाण प्रतिशत टक्क फीसदी फ़ीसदी न्यूनतम निम्न किमान कमाल कमीत अधिकतम उच्च ऊपर वर खाली नीचे
पहल पहिल शीर्ष टॉप शेवट आखिरी अंतिम पासून पर्यंत वाल वाले वाली दोन दोनो दोनों दोन्ह तिन्ह
कारण वजह अनुसार मुताबिक नुसार बद्दल विषय बारे पेक्षा प्रत्येक दर कुल एकूण औसत सरासरी मान मूल्य मूल्यांकन हिसाब
आकलन रिपोर्ट अहवाल उपलब्ध मात्रा हेक्टेयर हेक्टर मीटर लीटर लिटर बारिश पाऊस पावस उन्हाळ हिवाळ मानसून
मान्सून गर्मी सर्दी सूखा दुष्काळ पीने पिण्य लोग लोक जगह ठिकाण जागा नाम नाव सवाल प्रश्न उत्तर मतलब अर्थ
समझ समज मदत काल काळ वेळ समय दिन संख्या गिनती मोज नंबर क्रम रैंक लगभग सुमारे करीब बीच दरम्यान
दौरान बाद पहले आधी नंतर पुढ आगे मिल मिळ लग लाग चाल पड़ पड वापरल सरकार योजना परिषद घरों घर
दहा पाच सहा नऊ वीस पंधरा बघ पाह देख मासिक वार्षिक ट्रेंड रुझान कल शेअर हिस्स वाटा
जनवरी जानेवारी फरवरी फ़रवरी फेब्रुवारी मार्च अप्रैल एप्रिल मई जून जुलाई जुलै अगस्त ऑगस्ट सितंबर
सितम्बर सप्टेंबर अक्टूबर अक्तूबर ऑक्टोबर नवंबर नवम्बर नोव्हेंबर दिसंबर दिसम्बर डिसेंबर
कमजोर बेहतर चांगल वाईट खराब ख़राब निर्धारित अंदाज अनुमान आवश्यक पाहता शकाल शकता शकतो येईल येतील विज्ञान सालों वर्षों दर्ज प्रकार
उत्तरी दक्षिण पश्चिम पूर्व मध्य महाराष्ट्र
"""

# "Which", "critical" and the like, and what comes before or after a name.
BEFORE_NAME = {"in", "at", "near", "around", "from", "of", "for", "about", "inside"}
BEFORE_NAME |= {"across", "within", "district", "taluka", "tehsil", "tahsil"}
AFTER_NAME = {key(w) for w in word_list("में मे का की के को से मध्ये मधील ka ki ke ko")}
AFTER_NAME |= {"mein", "mai", "madhe", "madhye", "madhil", "madhle", "madhli"}
LOCATIVE = tuple(
    key(ending)
    for ending in word_list(
        "मध्ये मधील मधले मधली मधला तील ात ीत ूत ेत चा ची चे च्या "
        "madhe madhye madhil madhle madhli madhla"
    )
)

_ENTRIES = [w for w in f"{ENGLISH} {ROMAN} {DEVANAGARI}".split()]
_EXACT = {key(w) for w in _ENTRIES if not w.endswith("*")}
_STARTS = tuple(
    key(w)
    for w in _ENTRIES
    if w.endswith("*") or (is_devanagari(w) and len(key(w)) > 2)
)


def is_listed(word: str) -> bool:
    """True when the whole word is on a list, not only its beginning."""
    return key(word) in _EXACT


def is_ordinary(word: str) -> bool:
    """True for everyday words, numbers, short words and scripts we cannot check."""
    name = key(word)
    checked = name.isascii() or is_devanagari(name)
    if not checked or len(name) < 3 or any(c.isdigit() for c in name):
        return True
    return name in _EXACT or name.startswith(_STARTS)


# Regions of the state. The reports have no figures for them.
REGION = re.compile(
    r"\b(?:vidarbh\w*|marathwad\w*|khandesh\w*|konkan(?!i)\w*)|"
    r"\b(?:north|south|east|west|central|paschim|uttar|purva|dakshin|madhya)(?:ern)?"
    r"\s+maharashtra|"
    r"(?:विदर्भ|मराठवाड|खानदेश|कोकण(?!ी)|कोंकण(?!ी)|"
    r"(?:पश्चिम|उत्तर|पूर्व|दक्षिण|मध्य)\s+महाराष्ट्र)[\u0900-\u097F]*",
    re.IGNORECASE,
)
DIVISION = re.compile(r"divisions?$|विभाग|संभाग|vibhag|sambhag", re.IGNORECASE)
