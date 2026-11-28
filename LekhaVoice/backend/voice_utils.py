"""Multilingual (Telugu, English, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali,
Gujarati, Punjabi + Tanglish/Hinglish) understanding of spoken business text.
Speech-to-text and text-to-speech run in the browser; this module turns the
transcript into structured entries and builds replies in the user's language."""
import re, unicodedata
from datetime import date, timedelta

# ---------- spoken reply templates (one line per key, in KEYS order) ----------
KEYS = ("heard saved cancelled repeat ask_type ask_name ask_amt credit_added pay_recv "
        "ans_profit ans_exp ans_sales owe none_owe cust_bal low no_low periods types").split()
_L = {}
_L["en"] = """I understood {list}. Total {total}. Should I save this?
Saved.
Cancelled. Nothing was saved.
Sorry, I could not understand. Please say it again.
Was this a sale, an expense, or credit?
Which customer is this for?
What is the amount?
{amt} credit added for {name}. Outstanding balance is now {bal}.
{amt} received from {name}. Balance is now {bal}.
{period}: sales {s}, expenses {e}, estimated profit {p}.
{period}: expenses {e}.
{period}: sales {s}.
{n} customers owe you {t} in total. {list}
No customer owes you anything.
{name} owes you {bal}.
Low stock: {list}.
All stock levels are fine.
today|yesterday|this week|this month
sale|expense|credit|payment|purchase"""
_L["te"] = """నేను అర్థం చేసుకున్నది: {list}. మొత్తం {total}. దీన్ని సేవ్ చేయమంటారా?
సేవ్ అయింది.
రద్దు చేయబడింది. ఏదీ సేవ్ కాలేదు.
క్షమించండి, అర్థం కాలేదు. దయచేసి మళ్లీ చెప్పండి.
ఇది అమ్మకమా, ఖర్చా, లేక అప్పా?
ఇది ఏ కస్టమర్‌కు?
మొత్తం ఎంత?
{name} కు {amt} అప్పు జోడించబడింది. ఇప్పుడు మొత్తం బాకీ {bal}.
{name} నుండి {amt} అందింది. ఇప్పుడు బాకీ {bal}.
{period}: అమ్మకాలు {s}, ఖర్చులు {e}, అంచనా లాభం {p}.
{period}: ఖర్చులు {e}.
{period}: అమ్మకాలు {s}.
{n} మంది కస్టమర్లు మీకు మొత్తం {t} బాకీ ఉన్నారు. {list}
ఎవరూ మీకు బాకీ లేరు.
{name} మీకు {bal} బాకీ ఉన్నారు.
స్టాక్ తక్కువ: {list}.
అన్ని స్టాక్ సరిపడా ఉంది.
ఈ రోజు|నిన్న|ఈ వారం|ఈ నెల
అమ్మకం|ఖర్చు|అప్పు|చెల్లింపు|కొనుగోలు"""
_L["hi"] = """मैंने समझा: {list}. कुल {total}. क्या इसे सेव करूँ?
सेव हो गया।
रद्द किया गया। कुछ भी सेव नहीं हुआ।
माफ़ कीजिए, समझ नहीं आया। कृपया फिर से बोलें।
यह बिक्री है, खर्च है या उधार?
यह किस ग्राहक के लिए है?
रकम कितनी है?
{name} के लिए {amt} उधार जोड़ा गया। अब कुल बकाया {bal} है।
{name} से {amt} मिले। अब बकाया {bal} है।
{period}: बिक्री {s}, खर्च {e}, अनुमानित मुनाफ़ा {p}।
{period}: खर्च {e}।
{period}: बिक्री {s}।
{n} ग्राहकों पर कुल {t} बकाया है। {list}
किसी पर कोई बकाया नहीं है।
{name} पर {bal} बकाया है।
कम स्टॉक: {list}।
सारा स्टॉक ठीक है।
आज|कल|इस हफ़्ते|इस महीने
बिक्री|खर्च|उधार|भुगतान|खरीद"""
_L["ta"] = """நான் புரிந்துகொண்டது: {list}. மொத்தம் {total}. இதைச் சேமிக்கவா?
சேமிக்கப்பட்டது.
ரத்து செய்யப்பட்டது. எதுவும் சேமிக்கப்படவில்லை.
மன்னிக்கவும், புரியவில்லை. மீண்டும் சொல்லுங்கள்.
இது விற்பனையா, செலவா, அல்லது கடனா?
இது எந்த வாடிக்கையாளருக்கு?
தொகை எவ்வளவு?
{name} க்கு {amt} கடன் சேர்க்கப்பட்டது. இப்போதைய நிலுவை {bal}.
{name} இடமிருந்து {amt} பெறப்பட்டது. நிலுவை {bal}.
{period}: விற்பனை {s}, செலவு {e}, மதிப்பிடப்பட்ட லாபம் {p}.
{period}: செலவு {e}.
{period}: விற்பனை {s}.
{n} வாடிக்கையாளர்கள் மொத்தம் {t} தர வேண்டும். {list}
யாரும் உங்களுக்குப் பணம் தர வேண்டியதில்லை.
{name} உங்களுக்கு {bal} தர வேண்டும்.
குறைந்த இருப்பு: {list}.
அனைத்து இருப்பும் சரியாக உள்ளது.
இன்று|நேற்று|இந்த வாரம்|இந்த மாதம்
விற்பனை|செலவு|கடன்|செலுத்துதல்|கொள்முதல்"""
_L["kn"] = """ನಾನು ಅರ್ಥಮಾಡಿಕೊಂಡದ್ದು: {list}. ಒಟ್ಟು {total}. ಇದನ್ನು ಉಳಿಸಲೇ?
ಉಳಿಸಲಾಗಿದೆ.
ರದ್ದು ಮಾಡಲಾಗಿದೆ. ಏನೂ ಉಳಿಸಿಲ್ಲ.
ಕ್ಷಮಿಸಿ, ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ.
ಇದು ಮಾರಾಟವೇ, ಖರ್ಚೇ ಅಥವಾ ಸಾಲವೇ?
ಇದು ಯಾವ ಗ್ರಾಹಕರಿಗೆ?
ಮೊತ್ತ ಎಷ್ಟು?
{name} ಗೆ {amt} ಸಾಲ ಸೇರಿಸಲಾಗಿದೆ. ಈಗಿನ ಬಾಕಿ {bal}.
{name} ಅವರಿಂದ {amt} ಬಂದಿದೆ. ಬಾಕಿ {bal}.
{period}: ಮಾರಾಟ {s}, ಖರ್ಚು {e}, ಅಂದಾಜು ಲಾಭ {p}.
{period}: ಖರ್ಚು {e}.
{period}: ಮಾರಾಟ {s}.
{n} ಗ್ರಾಹಕರು ಒಟ್ಟು {t} ಕೊಡಬೇಕು. {list}
ಯಾರೂ ನಿಮಗೆ ಹಣ ಕೊಡಬೇಕಿಲ್ಲ.
{name} ನಿಮಗೆ {bal} ಕೊಡಬೇಕು.
ಕಡಿಮೆ ಸ್ಟಾಕ್: {list}.
ಎಲ್ಲಾ ಸ್ಟಾಕ್ ಸರಿಯಾಗಿದೆ.
ಇಂದು|ನಿನ್ನೆ|ಈ ವಾರ|ಈ ತಿಂಗಳು
ಮಾರಾಟ|ಖರ್ಚು|ಸಾಲ|ಪಾವತಿ|ಖರೀದಿ"""
_L["ml"] = """ഞാൻ മനസ്സിലാക്കിയത്: {list}. ആകെ {total}. ഇത് സേവ് ചെയ്യട്ടെ?
സേവ് ചെയ്തു.
റദ്ദാക്കി. ഒന്നും സേവ് ചെയ്തിട്ടില്ല.
ക്ഷമിക്കണം, മനസ്സിലായില്ല. ദയവായി ഒന്നുകൂടി പറയൂ.
ഇത് വിൽപ്പനയാണോ, ചെലവാണോ, കടമാണോ?
ഇത് ഏത് ഉപഭോക്താവിനാണ്?
തുക എത്രയാണ്?
{name} ന് {amt} കടം ചേർത്തു. ഇപ്പോഴത്തെ ബാക്കി {bal}.
{name} ൽ നിന്ന് {amt} ലഭിച്ചു. ബാക്കി {bal}.
{period}: വിൽപ്പന {s}, ചെലവ് {e}, ഏകദേശ ലാഭം {p}.
{period}: ചെലവ് {e}.
{period}: വിൽപ്പന {s}.
{n} ഉപഭോക്താക്കൾ ആകെ {t} തരാനുണ്ട്. {list}
ആരും നിങ്ങൾക്ക് പണം തരാനില്ല.
{name} നിങ്ങൾക്ക് {bal} തരാനുണ്ട്.
സ്റ്റോക്ക് കുറവ്: {list}.
എല്ലാ സ്റ്റോക്കും മതിയായുണ്ട്.
ഇന്ന്|ഇന്നലെ|ഈ ആഴ്ച|ഈ മാസം
വിൽപ്പന|ചെലവ്|കടം|പേയ്‌മെന്റ്|വാങ്ങൽ"""
_L["mr"] = """मला समजले: {list}. एकूण {total}. हे सेव्ह करू का?
सेव्ह झाले.
रद्द केले. काहीही सेव्ह झाले नाही.
माफ करा, समजले नाही. कृपया पुन्हा सांगा.
ही विक्री आहे, खर्च आहे की उधार?
हे कोणत्या ग्राहकासाठी आहे?
रक्कम किती आहे?
{name} साठी {amt} उधार जोडले. आता एकूण थकबाकी {bal} आहे.
{name} कडून {amt} मिळाले. थकबाकी {bal} आहे.
{period}: विक्री {s}, खर्च {e}, अंदाजे नफा {p}.
{period}: खर्च {e}.
{period}: विक्री {s}.
{n} ग्राहकांकडे एकूण {t} थकबाकी आहे. {list}
कोणाकडेही थकबाकी नाही.
{name} कडे {bal} थकबाकी आहे.
कमी साठा: {list}.
सर्व साठा ठीक आहे.
आज|काल|या आठवड्यात|या महिन्यात
विक्री|खर्च|उधार|भरणा|खरेदी"""
_L["bn"] = """আমি বুঝেছি: {list}। মোট {total}। এটা কি সেভ করব?
সেভ হয়েছে।
বাতিল করা হয়েছে। কিছুই সেভ হয়নি।
দুঃখিত, বুঝতে পারিনি। অনুগ্রহ করে আবার বলুন।
এটা কি বিক্রি, খরচ, নাকি ধার?
এটা কোন গ্রাহকের জন্য?
টাকার পরিমাণ কত?
{name} এর জন্য {amt} ধার যোগ হয়েছে। এখন মোট বাকি {bal}।
{name} এর কাছ থেকে {amt} পাওয়া গেছে। বাকি {bal}।
{period}: বিক্রি {s}, খরচ {e}, আনুমানিক লাভ {p}।
{period}: খরচ {e}।
{period}: বিক্রি {s}।
{n} জন গ্রাহকের কাছে মোট {t} পাওনা আছে। {list}
কারও কাছে কিছু পাওনা নেই।
{name} আপনাকে {bal} দেবে।
স্টক কম: {list}।
সব স্টক ঠিক আছে।
আজ|গতকাল|এই সপ্তাহে|এই মাসে
বিক্রি|খরচ|ধার|পরিশোধ|ক্রয়"""
_L["gu"] = """મેં સમજ્યું: {list}. કુલ {total}. શું આ સેવ કરું?
સેવ થઈ ગયું.
રદ કર્યું. કંઈ સેવ થયું નથી.
માફ કરજો, સમજાયું નહીં. કૃપા કરીને ફરી બોલો.
આ વેચાણ છે, ખર્ચ છે કે ઉધાર?
આ કયા ગ્રાહક માટે છે?
રકમ કેટલી છે?
{name} માટે {amt} ઉધાર ઉમેર્યું. હવે કુલ બાકી {bal} છે.
{name} પાસેથી {amt} મળ્યા. બાકી {bal} છે.
{period}: વેચાણ {s}, ખર્ચ {e}, અંદાજિત નફો {p}.
{period}: ખર્ચ {e}.
{period}: વેચાણ {s}.
{n} ગ્રાહકો પાસે કુલ {t} બાકી છે. {list}
કોઈ પાસે કંઈ બાકી નથી.
{name} પાસે {bal} બાકી છે.
ઓછો સ્ટોક: {list}.
બધો સ્ટોક બરાબર છે.
આજે|ગઈકાલે|આ અઠવાડિયે|આ મહિને
વેચાણ|ખર્ચ|ઉધાર|ચુકવણી|ખરીદી"""
_L["pa"] = """ਮੈਂ ਸਮਝਿਆ: {list}। ਕੁੱਲ {total}। ਕੀ ਇਸਨੂੰ ਸੇਵ ਕਰਾਂ?
ਸੇਵ ਹੋ ਗਿਆ।
ਰੱਦ ਕੀਤਾ ਗਿਆ। ਕੁਝ ਸੇਵ ਨਹੀਂ ਹੋਇਆ।
ਮਾਫ਼ ਕਰਨਾ, ਸਮਝ ਨਹੀਂ ਆਇਆ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਬੋਲੋ।
ਇਹ ਵਿਕਰੀ ਹੈ, ਖਰਚ ਹੈ ਜਾਂ ਉਧਾਰ?
ਇਹ ਕਿਸ ਗਾਹਕ ਲਈ ਹੈ?
ਰਕਮ ਕਿੰਨੀ ਹੈ?
{name} ਲਈ {amt} ਉਧਾਰ ਜੋੜਿਆ ਗਿਆ। ਹੁਣ ਕੁੱਲ ਬਕਾਇਆ {bal} ਹੈ।
{name} ਤੋਂ {amt} ਮਿਲੇ। ਬਕਾਇਆ {bal} ਹੈ।
{period}: ਵਿਕਰੀ {s}, ਖਰਚ {e}, ਅੰਦਾਜ਼ਨ ਮੁਨਾਫ਼ਾ {p}।
{period}: ਖਰਚ {e}।
{period}: ਵਿਕਰੀ {s}।
{n} ਗਾਹਕਾਂ ਤੋਂ ਕੁੱਲ {t} ਲੈਣੇ ਹਨ। {list}
ਕਿਸੇ ਤੋਂ ਕੁਝ ਲੈਣਾ ਨਹੀਂ।
{name} ਤੋਂ {bal} ਲੈਣੇ ਹਨ।
ਘੱਟ ਸਟਾਕ: {list}।
ਸਾਰਾ ਸਟਾਕ ਠੀਕ ਹੈ।
ਅੱਜ|ਕੱਲ੍ਹ|ਇਸ ਹਫ਼ਤੇ|ਇਸ ਮਹੀਨੇ
ਵਿਕਰੀ|ਖਰਚ|ਉਧਾਰ|ਭੁਗਤਾਨ|ਖਰੀਦ"""
T = {k: dict(zip(KEYS, v.strip().split("\n"))) for k, v in _L.items()}


def tr(lang, key, **kw):
    s = T.get(lang, T["en"]).get(key) or T["en"][key]   # other languages fall back to English
    return s.format(**kw) if kw else s


def inr(n):
    n = round(n)
    s = str(abs(n))
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return "₹" + ("-" if n < 0 else "") + s


# ---------- keyword dictionaries (native script + romanised/Tanglish) ----------
KW = {
    "payment": ["paid back", "repaid", "returned", "gave back", "settled", "paid me", "చెల్లించ", "తిరిగి ఇచ్చ",
                "चुकाया", "लौटाया", "वापस", "भुगतान", "திருப்பி", "ಮರಳಿ", "തിരികെ", "ফেরত", "પાછા", "ਵਾਪਸ"],
    "credit": ["credit", "udhar", "udhaar", "loan", "on account", "అప్పు", "బాకీ", "అరువు", "उधार", "कर्ज",
               "கடன்", "ಸಾಲ", "കടം", "ধার", "বাকি", "ઉધાર", "ਉਧਾਰ", "appu", "baki"],
    "purchase": ["bought", "buy", "purchase", "కొన్న", "కొనుగోలు", "खरीद", "வாங்கி", "ಖರೀದಿ", "വാങ്ങ",
                 "কিন", "ખરીદ", "ਖਰੀਦ", "konnanu", "kharid"],
    "expense": ["expense", "spent", "spend", "kharch", "rent", "electricity", "salary", "transport",
                "ఖర్చు", "खर्च", "செலவு", "ಖರ್ಚು", "ചെലവ്", "খরচ", "ખર્ચ", "ਖਰਚ"],
    "sale": ["sold", "sale", "sell", "ammanu", "ammaanu", "becha", "bechaa", "bika", "vikri", "అమ్మ", "విక్రయ",
             "बेच", "बिक", "विक्रि", "விற்", "ಮಾರ", "വിറ്റ", "വിൽ", "বিক্রি", "বেচ", "વેચ", "ਵੇਚ", "ਵਿਕ"],
}
ITEMLIKE = {"rent", "electricity", "salary", "transport"}   # words that are also item names
PER = {
    "yesterday": ["yesterday", "నిన్న", "कल", "நேற்று", "ನಿನ್ನೆ", "ഇന്നലെ", "গতকাল", "ગઈકાલ", "ਕੱਲ੍ਹ", "ਕੱਲ", "ninna"],
    "week": ["week", "వారం", "हफ्त", "सप्ताह", "வாரம்", "ವಾರ", "ആഴ്ച", "সপ্তাহ", "અઠવાડિ", "ਹਫ਼ਤ", "ਹਫਤ"],
    "month": ["month", "నెల", "महीन", "மாதம்", "ತಿಂಗಳ", "മാസ", "মাস", "મહિન", "ਮਹੀਨ"],
    "today": ["today", "ఈ రోజు", "ఈరోజు", "నేడు", "आज", "இன்று", "ಇಂದು", "ഇന്ന്", "আজ", "આજ", "ਅੱਜ"],
}
QW = ["how much", "how many", "what", "who", "which", "show", "tell", "list", "total", "balance", "ఎంత", "ఎవరు",
      "ఎవరి", "ఏమి", "ఏంటి", "ఎన్ని", "చెప్పు", "कितना", "कितने", "कितनी", "कौन", "क्या", "बताओ", "बताइए",
      "எவ்வளவு", "யார்", "என்ன", "ಎಷ್ಟು", "ಯಾರು", "ಏನು", "എത്ര", "ആര്", "എന്ത്", "কত", "কে", "কী",
      "કેટલા", "કેટલું", "કોણ", "શું", "ਕਿੰਨਾ", "ਕਿੰਨੇ", "ਕੌਣ", "ਕੀ"]
TOPICS = [
    ("stock", ["stock", "inventory", "స్టాక్", "स्टॉक", "ஸ்டாக்", "ಸ್ಟಾಕ್", "സ്റ്റോക്ക്", "স্টক", "સ્ટોક", "ਸਟਾਕ"]),
    ("credit", ["owe", "pending", "credit", "due", "outstanding", "బాకీ", "అప్పు", "ఇవ్వాల", "उधार", "बकाया",
                "देना", "கடன்", "ಸಾಲ", "കടം", "বাকি", "ধার", "ઉધાર", "ਉਧਾਰ", "ਲੈਣ"]),
    ("expense", ["expense", "spent", "spend", "kharch", "ఖర్చు", "खर्च", "செலவு", "ಖರ್ಚು", "ചെലവ്", "খরচ", "ખર્ચ", "ਖਰਚ"]),
    ("profit", ["earn", "profit", "income", "made", "లాభ", "సంపాద", "कमा", "मुनाफ", "लाभ", "नफा", "லாப",
                "ಲಾಭ", "ലാഭ", "লাভ", "નફો", "ਮੁਨਾਫ", "ਕਮਾ"]),
    ("sales", ["sale", "sold", "sell", "అమ్మ", "बिक", "बेच", "विक्रि", "விற்ப", "ಮಾರಾಟ", "വിൽപ", "বিক্রি", "વેચાણ", "ਵਿਕ"]),
]
STOP = set("""i a an the for of to worth took take taken on from at in my me and is was got gave give today
yesterday rupees rupee rs inr he she his her him ki ku ko ne se ka ke mattu aur with by some total amount now
just also please did had has have new very paid pays gave""".split())
NSTOP_EXACT = {"కి", "కు", "ని", "ను", "లో", "ఈ", "ने", "को", "के", "का", "की", "से", "है", "हैं", "में", "ਨੇ", "ਨੂੰ",
               "ਦਾ", "ਦੀ", "ಗೆ", "ന്"}
NSTOP_PREFIX = ("రూపాయ", "తీసుకు", "ఇచ్చ", "ఇప్పుడు", "నేను", "रुप", "मैंने", "लिया", "दिया", "ரூபா",
                "ರೂಪಾಯಿ", "ನಾನು", "രൂപ", "ഞാൻ", "টাকা", "আমি", "રૂપિયા", "ਰੁਪਏ", "ਮੈਂ", "తీసు", "எடுத்", "ತೆಗೆದು",
                "എടുത്", "নিয়ে", "લીધ", "ਲਿਆ")
PRON = {"he", "his", "him", "she", "her"}
PRON_N = ["అతను", "అతని", "ఆమె", "వాళ్ళు", "వాడు", "वह", "उसने", "उसका", "उसकी", "அவர்", "ಅವರು", "അവൻ", "সে", "તે", "ਉਹ"]

AMT = re.compile(r"(?:₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(thousand|lakhs?|k\b|వేలు|వేల|లక్ష\w*|हज़ार|हजार|लाख|"
                 r"ஆயிரம்|லட்சம்|ಸಾವಿರ|ಲಕ್ಷ|ആയിരം|ലക്ഷം|হাজার|লাখ|હજાર|લાખ|ਹਜ਼ਾਰ|ਲੱਖ)?", re.I)
LAKH = ("lakh", "లక్ష", "लाख", "லட்ச", "ಲಕ್ಷ", "ലക്ഷ", "লাখ", "લાખ", "ਲੱਖ")
QTY = re.compile(r"(\d+(?:\.\d+)?)\s*(kgs?|kilos?|కిలో\w*|किलो\w*|கிலோ\w*|ಕಿಲೋ\w*|കിലോ\w*|কেজি|કિલો\w*|ਕਿਲੋ\w*|"
                 r"packets?|pieces?|pcs|litres?|liters?|ltr|dozen|లీటర్\w*|लीटर\w*)", re.I)
SPLIT = re.compile(r"\s*(?:,(?!\d{3})|;|\band\b|\bthen\b|\baur\b|\bmattu\b|మరియు|और|மற்றும்|ಮತ್ತು|ഒപ്പം|এবং|અને|ਅਤੇ)\s*", re.I)


def norm(text):
    out = []
    for c in text:
        if c.isdigit() and not c.isascii():
            try:
                c = str(unicodedata.digit(c))
            except ValueError:
                pass
        out.append(c)
    return "".join(out)


def has(t, words):
    for w in words:
        if w.isascii():
            if re.search(r"\b" + re.escape(w), t):
                return True
        elif w in t:
            return True
    return False


def detect_type(t):
    if has(t, KW["payment"]) or (re.search(r"\bpaid\s+(?:rs\.?|₹)?\s*\d", t) and not has(t, KW["expense"] + KW["purchase"])):
        return "payment"
    for k in ("credit", "purchase", "expense", "sale"):
        if has(t, KW[k]):
            return k
    return None


def period_of(t):
    for k in ("yesterday", "week", "month", "today"):
        if has(t, PER[k]):
            return k
    return None


def is_query(text):
    t = norm(text).lower()
    return (has(t, QW) or "?" in t) and not re.search(r"\d", t)


def query_topic(t):
    for k, w in TOPICS:
        if has(t, w):
            return k
    return None


def has_pronoun(t):
    return bool(set(re.findall(r"\w+", t)) & PRON) or any(p in t for p in PRON_N)


def find_amount(text):
    ms = list(AMT.finditer(norm(text)))
    if not ms:
        return None
    m = ms[-1]
    v = float(m.group(1).replace(",", ""))
    g = (m.group(2) or "").lower()
    if g:
        v *= 100000 if any(g.startswith(l) for l in LAKH) else 1000
    return v


_ALLKW = [w for k in KW for w in KW[k]]
_ALLPER = [w for k in PER for w in PER[k]]


def _dropword(tk):
    if tk in STOP or tk in NSTOP_EXACT or tk.startswith(NSTOP_PREFIX):
        return True
    return tk not in ITEMLIKE and (has(tk, _ALLKW) or has(tk, _ALLPER))


def parse_tx(text, known, ctx):
    """Turn a transcript into a list of draft entries (nothing is saved here)."""
    t = norm(text)
    tl = t.lower()
    d = date.today() - timedelta(days=1) if period_of(tl) == "yesterday" else date.today()
    last = detect_type(tl)
    items = []
    for seg in [s for s in SPLIT.split(t) if s and s.strip()]:
        sl = seg.lower()
        own = detect_type(sl)
        if own is None and not re.search(r"\d", seg):
            continue                                     # filler like "today" – ignore
        ty = own or last
        last = ty
        qty = unit = None
        q = QTY.search(seg)
        if q:
            qty, u = float(q.group(1)), q.group(2).lower()
            unit = "L" if re.match(r"l|లీ|ली", u) else "pcs" if re.match(r"pack|piece|pcs|dozen", u) else "kg"
            seg = seg[:q.start()] + " " + seg[q.end():]
        amt = find_amount(seg)
        rest = re.sub(r"[₹.,?!;:()]", " ", AMT.sub(" ", seg))
        cust = next((n for n in known if n.lower() in sl), None)
        toks = [x for x in rest.split() if not _dropword(x.lower())]
        if cust:
            toks = [x for x in toks if x.lower() not in cust.lower().split()]
        caps = [x for x in toks if x.isascii() and x[0].isupper()]
        if ty in ("credit", "payment") and not cust:
            if caps:
                cust = caps[0]
            elif toks and not toks[0].isascii():
                cust = toks[0]
            if cust:
                toks.remove(cust)
            elif has_pronoun(sl) and ctx.get("customer"):
                cust = ctx["customer"]
        elif len(toks) > len(caps):
            toks = [x for x in toks if x not in caps]
        item = " ".join(toks[:3]) or ("Payment received" if ty == "payment" else "General")
        items.append({"type": ty, "item": item[:1].upper() + item[1:] if item.isascii() else item,
                      "amount": amt, "qty": qty, "unit": unit, "customer": cust, "date": d.isoformat()})
    return items
