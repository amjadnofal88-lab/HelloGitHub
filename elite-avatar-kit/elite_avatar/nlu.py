"""Language detection and keyword intents (Arabic incl. Arabizi, English, Hebrew).

The engine is rule-based on purpose: price, coverage, payment and hand-off
requests are always caught here before any optional language model is used.
"""

import re

_AR_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")
_HE_POINTS = re.compile(r"[\u0591-\u05BD\u05BF-\u05C7]")
_AR_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

_AR_LETTERS = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
_HE_LETTERS = re.compile(r"[\u05D0-\u05EA]")
_LATIN_LETTERS = re.compile(r"[A-Za-z]")

# Arabic written in Latin letters (common among Palestinian customers).
_ARABIZI = re.compile(
    r"\b(marhaba|mar7aba|ahlan|ahlen|salam|kifak|keefak|kifik|shu|shou|esh|bdi|biddi|"
    r"badi|ta2meen|ta2min|tameen|ta2seet|ta2sit|tarkhees|tarkhis|mwazaf|mowazaf|"
    r"muwazaf|2adesh|adesh|kaddesh|se3r|si3r|shukran|ysalmo|yislamo|ma3"
    r"|7adeth|7adth|elzami|ilzami|shamel|shamil)\b"
    r"|\b[a-z]+[2357][a-z]+\b"
    r"|\b[2357](?!(?:rd|nd|st|th)\b)[a-z]{2,}\b",
    re.IGNORECASE,
)


def to_ascii_digits(text):
    return (text or "").translate(_AR_INDIC)


def normalize(text):
    """Lower-case, strip Arabic diacritics and Hebrew points, unify letters."""
    s = to_ascii_digits(text or "").strip().lower()
    s = _AR_DIACRITICS.sub("", s)
    s = _HE_POINTS.sub("", s)
    s = (
        s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
        .replace("ة", "ه").replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و")
    )
    s = s.replace("׳", "'").replace("״", '"').replace("’", "'")
    s = re.sub(r"\s+", " ", s)
    return s


def detect_lang(text, fallback="ar"):
    """Return 'ar', 'en' or 'he' for a customer message.

    Script decides; Latin text that looks like Arabizi is answered in Arabic.
    Messages without letters (digits, emoji) keep the current language.
    """
    text = text or ""
    ar = len(_AR_LETTERS.findall(text))
    he = len(_HE_LETTERS.findall(text))
    la = len(_LATIN_LETTERS.findall(text))
    if ar == he == la == 0:
        return fallback
    best = max(ar, he, la)
    if [ar, he, la].count(best) > 1:
        return fallback
    if best == ar:
        return "ar"
    if best == he:
        return "he"
    if _ARABIZI.search(text):
        return "ar"
    return "en"


def _kw(*words):
    return tuple(normalize(w) for w in words)


# Substring keywords (Arabic and Hebrew attach prefixes, so substrings work).
# English uses word-boundary regexes to avoid matches inside other words.
INTENTS = {
    "accident": {
        "sub": _kw("حادث", "تصادم", "خبطني", "صدمني", "دعمني", "دعمت", "مطالبه",
                   "תאונה", "תביעה", "התנגשות", "7adeth", "7adth"),
        "re": [r"\baccident", r"\bcrash", r"\bcollision", r"\bclaim\b", r"\bclaims\b"],
    },
    "identity": {
        "sub": _kw("את בוט", "אתה בוט", "את רובוט", "את אמיתית", "את בת אדם", "את בן אדם",
                   "את בינה מלאכותית", "את נציגה אמיתית"),
        "re": [r"\bانت(ي)? (روبوت|بوت|انسان|انسانه|بني ادم|حقيقي|حقيقيه|ذكاء|موظف|موظفه|برنامج)",
               r"\bهل (انت|انتي) ",
               r"\bare you (a )?(human|bot|robot|real|ai|person|machine)\b",
               r"\bis this (a )?(bot|human|real person|ai)\b", r"\bchat ?bot\b",
               r"\byou(\'re| are) (a )?(bot|robot|ai)\b"],
    },
    "handoff": {
        "sub": _kw("موظف", "بشري", "مندوب", "خدمه العملاء", "حدا يحكي", "احكي مع حدا",
                   "اتصلوا فيي", "اتصلي فيي", "يتصل فيي", "يتصلوا فيي", "تتصلوا فيي", "حدا يتصل",
                   "حدا من المكتب", "بدي احكي مع", "بدي انسان", "شخص حقيقي", "mwazaf", "mowazaf",
                   "muwazaf", "נציג", "אדם אמיתי", "תתקשרו", "מוקד", "נציגה", "לדבר עם מישהו",
                   "לדבר עם בן אדם", "שיחזרו אליי", "מישהו יתקשר"),
        "re": [r"\bhuman\b", r"\bagent\b", r"\brepresentative\b", r"\breal person\b",
               r"\boperator\b", r"\bcall me\b", r"\bspeak to (someone|a person)\b",
               r"\btalk to (someone|a person)\b", r"\bcustomer service\b"],
    },
    "price": {
        "sub": _kw("سعر", "اسعار", "قديش", "قداش", "اديش", "تكلفه", "بكلف",
                   "تسعيره", "كم القسط", "كم حق", "كم بيطلع", "كم بتطلع",
                   "מחיר", "כמה עולה", "עלות", "הצעת מחיר", "זול", "יקר",
                   "2adesh", "adesh", "kaddesh", "se3r", "si3r"),
        "re": [r"\bبكم\b", r"\b(ال)?رخيص(ه)?\b", r"\b(ال)?ارخص\b", r"\bprice", r"\bcost", r"\bhow much\b", r"\bquote\b", r"\bpremium\b",
               r"\bcheap", r"\bexpensive\b", r"\brates?\b"],
    },
    "coverage": {
        "sub": _kw("بيغطي", "بتغطي", "بغطي", "يغطي", "تغطي", "مغطى", "مغطي", "مغطا", "تغطيه",
                   "بيعوض", "بتعوض", "بيعوضوا", "تعويض", "مضمون", "بتضمن", "تضمنلي",
                   "بيدفعوا الي", "بيشمل", "بتشمل", "مشمول",
                   "מכוסה", "יכוסה", "יכסו", "מכסה", "יפצו", "פיצוי", "מובטח", "כיסוי",
                   "זה כולל", "כולל גם"),
        "re": [r"(?<!full )\bcover(s|ed|age)?\b", r"\bguarantee", r"\bcompensat",
               r"\b(does|will) (it|this|the policy|the insurance|they|comprehensive) (include|pay)\b",
               r"\bis (it|this|that|theft|fire|glass|the \w+) included\b"],
    },
    "installments": {
        "sub": _kw("تقسيط", "اقساط", "قسط", "دفعات", "شيكات", "بنكي", "تقسط",
                   "ta2seet", "ta2sit", "תשלומים", "פריסה", "בנק", "הוראת קבע", "צ'קים"),
        "re": [r"\b(ال|بال|لل|عال|ب)?بنك\b", r"\binstal+ments?\b", r"\bmonthly\b", r"\bsplit\b", r"\bbank\b", r"\bcheques?\b"],
    },
    "licensing": {
        "sub": _kw("ترخيص", "رخصه", "تجديد رخص", "tarkhees", "tarkhis", "רישוי", "רישיון רכב", "טסט"),
        "re": [r"\blicen[cs]", r"\bregistration\b", r"\brenew (my )?(car|vehicle)\b"],
    },
    "compulsory": {
        "sub": _kw("الزامي", "اجباري", "elzami", "ilzami", "חובה"),
        "re": [r"\bcompulsory\b", r"\bmandatory\b", r"\bobligatory\b"],
    },
    "third_party": {
        "sub": _kw("ضد الغير", "צד ג", "צד שלישי"),
        "re": [r"طرف (ال)?(ثالث|تالت)", r"\bthird[ -]party\b", r"\b3rd[ -]party\b"],
    },
    "comprehensive": {
        "sub": _kw("شامل", "shamel", "shamil", "מקיף"),
        "re": [r"\bcomprehensive\b", r"\bfull cover", r"\ball[ -]risks?\b"],
    },
    "payment": {
        "sub": _kw("ادفع", "بدي ادفع", "الدفع", "فيزا", "بطاقتي", "اصدر", "اصدرلي",
                   "طلعلي البوليصه", "ابعتلي البوليصه", "اشتري", "לשלם", "תשלום עכשיו",
                   "להנפיק", "לקנות", "אשראי"),
        "re": [r"\bpay\b", r"\bpayment\b", r"\bcredit card\b", r"\bissue (the |my |a )?policy\b",
               r"\bbuy\b", r"\bpurchase\b", r"\bcheckout\b"],
    },
    "help_choose": {
        "sub": _kw("ساعدني اختار", "ساعديني اختار", "مش عارف", "مش عارفه", "بتنصحيني",
                   "شو بتنصحي", "انصحيني", "اي وحده احسن", "ايش الافضل", "احسن شركه",
                   "شو الافضل", "احسن وحده", "תעזרי לי לבחור", "לא יודע", "לא יודעת", "מה מומלץ",
                   "הכי טובה", "הכי טוב", "איזו חברה", "תמליצי", "תמליץ"),
        "re": [r"\bhelp me (choose|pick|decide)\b", r"\bnot sure\b", r"\bis best\b",
               r"\bwhich (one|company|insurer)\b", r"\bbest (company|insurer|one)\b",
               r"\brecommend", r"\bdon\'?t know\b"],
    },
    "insure": {
        "sub": _kw("تامين", "اامن", "امن سيارتي", "امن عسيارتي", "بوليصه", "ta2meen", "ta2min",
                   "tameen", "לבטח", "ביטוח", "פוליסה"),
        "re": [r"\binsur", r"\bpolicy\b"],
    },
    "restart": {
        "sub": _kw("من جديد", "من الاول", "من اول", "מההתחלה"),
        "re": [r"\bstart over\b", r"\brestart\b", r"\breset\b"],
    },
    "thanks": {
        "sub": _kw("شكرا", "يسلمو", "مشكوره", "تسلمي", "يعطيكي العافيه", "shukran", "ysalmo",
                   "yislamo", "תודה"),
        "re": [r"\bthanks?\b", r"\bthank you\b", r"\bthx\b"],
    },
    "bye": {
        "sub": _kw("باي", "مع السلامه", "يلا باي", "להתראות", "ביי"),
        "re": [r"\bbye\b", r"\bgoodbye\b", r"\bsee you\b"],
    },
    "greeting": {
        "sub": _kw("مرحبا", "مرحبتين", "اهلين", "اهلا", "السلام عليكم", "صباح الخير",
                   "مسا الخير", "مساء الخير", "كيفك", "marhaba", "mar7aba", "ahlan", "salam",
                   "kifak", "keefak", "שלום", "היי", "בוקר טוב", "ערב טוב", "מה נשמע"),
        "re": [r"\bهلا\b", r"\bhi\b", r"\bhello\b", r"\bhey\b", r"\bgood (morning|evening|afternoon)\b"],
    },
}

COMPANY_KEYWORDS = {
    "horizon": _kw("الافق", "افق", "horizon", "אופק"),
    "oasis": _kw("الواحه", "واحه", "oasis", "אואזיס"),
    "oak": _kw("السنديان", "سنديان", "oak", "אלונה"),
}

SERVICE_INTENTS = ("compulsory", "third_party", "comprehensive", "licensing", "installments")


def _match(intent, norm):
    spec = INTENTS[intent]
    if any(k and k in norm for k in spec["sub"]):
        return True
    return any(re.search(p, norm) for p in spec["re"])


def intents(text):
    """Set of intent names found in a message."""
    norm = normalize(text)
    found = {name for name in INTENTS if _match(name, norm)}
    # "agent" alone in "licensed agent" style phrases is still a hand-off ask;
    # but a question about the assistant's identity is not.
    if "identity" in found:
        found.discard("handoff")
    return found


def services_in(found):
    """Service intents in priority order (most specific product first)."""
    order = ("third_party", "comprehensive", "compulsory", "licensing", "installments")
    return [s for s in order if s in found]


def company_in(text):
    norm = normalize(text)
    for company_id, words in COMPANY_KEYWORDS.items():
        for w in words:
            if re.fullmatch(r"[a-z]+", w):
                if re.search(r"\b%s\b" % re.escape(w), norm):
                    return company_id
            elif w in norm:
                return company_id
    return None
