"""Synthetic (fake) data for the Elite AI avatar demo.

Every company, bank and attribute below is invented for the prototype.
Nothing here describes a real insurer, a real bank, a real price or a real
coverage term. Replace this module with an approved data source only after
the pre-launch review in PRE_LAUNCH_TESTS.md.
"""

SERVICES = {
    "compulsory": {
        "ar": "تأمين إلزامي",
        "en": "Compulsory insurance",
        "he": "ביטוח חובה",
    },
    "third_party": {
        "ar": "تأمين طرف ثالث",
        "en": "Third-party insurance",
        "he": "ביטוח צד ג׳",
    },
    "comprehensive": {
        "ar": "تأمين شامل",
        "en": "Comprehensive insurance",
        "he": "ביטוח מקיף",
    },
    "licensing": {
        "ar": "ترخيص مركبة",
        "en": "Vehicle licensing",
        "he": "רישוי רכב",
    },
    "installments": {
        "ar": "تقسيط بنكي",
        "en": "Bank installments",
        "he": "פריסת תשלומים בבנק",
    },
}

# Services that are insurance products sold by a company.
PRODUCT_SERVICES = ("compulsory", "third_party", "comprehensive")

COMPANIES = [
    {
        "id": "horizon",
        "name": {
            "ar": "الأفق للتأمين (تجريبية)",
            "en": "Horizon Insurance (demo)",
            "he": "אופק ביטוח (הדגמה)",
        },
        "services": ["compulsory", "third_party", "comprehensive", "installments"],
        "strengths": ["claims", "digital"],
        "blurb": {
            "ar": "بالبيانات التجريبية، عندها متابعة مطالبات أونلاين وخدمة عملاء عن طريق الرسائل.",
            "en": "In the demo data, it offers online claim tracking and customer service by message.",
            "he": "בנתוני ההדגמה, יש לה מעקב תביעות אונליין ושירות לקוחות בהודעות.",
        },
    },
    {
        "id": "oasis",
        "name": {
            "ar": "الواحة للتأمين (تجريبية)",
            "en": "Oasis Insurance (demo)",
            "he": "אואזיס ביטוח (הדגמה)",
        },
        "services": ["compulsory", "third_party", "comprehensive", "installments"],
        "strengths": ["installments", "branch"],
        "blurb": {
            "ar": "بالبيانات التجريبية، بتتعامل مع أكتر من بنك تجريبي للتقسيط، وعندها فروع بأكتر من مدينة.",
            "en": "In the demo data, it works with several demo banks for installments and has branches in several cities.",
            "he": "בנתוני ההדגמה, היא עובדת עם כמה בנקי הדגמה לפריסת תשלומים ויש לה סניפים בכמה ערים.",
        },
    },
    {
        "id": "oak",
        "name": {
            "ar": "السنديان للتأمين (تجريبية)",
            "en": "Oak Insurance (demo)",
            "he": "אלונה ביטוח (הדגמה)",
        },
        "services": ["compulsory", "third_party", "comprehensive"],
        "strengths": ["branch", "claims"],
        "blurb": {
            "ar": "بالبيانات التجريبية، عندها شبكة كراجات متعاقدة وفروع قريبة بالمدن الرئيسية.",
            "en": "In the demo data, it has a network of contracted garages and branches in the main cities.",
            "he": "בנתוני ההדגמה, יש לה רשת מוסכי הסדר וסניפים בערים המרכזיות.",
        },
    },
]

DEMO_BANKS = [
    {"ar": "بنك السهل (تجريبي)", "en": "Sahel Bank (demo)", "he": "בנק סהל (הדגמה)"},
    {"ar": "بنك الكرمل (تجريبي)", "en": "Carmel Bank (demo)", "he": "בנק כרמל (הדגמה)"},
]

# Customer priorities offered by "help me choose" and the company strength
# that matches each one.
PREFERENCES = {
    "claims": {
        "ar": "سرعة متابعة المطالبات",
        "en": "Fast claim follow-up",
        "he": "טיפול מהיר בתביעות",
    },
    "installments": {
        "ar": "إمكانية التقسيط",
        "en": "Installment options",
        "he": "אפשרות לפריסת תשלומים",
    },
    "branch": {
        "ar": "فرع قريب",
        "en": "A nearby branch",
        "he": "סניף קרוב",
    },
    "digital": {
        "ar": "خدمة أونلاين",
        "en": "Online service",
        "he": "שירות אונליין",
    },
}

STRENGTH_REASON = {
    "claims": {
        "ar": "بالبيانات التجريبية مركّزة على متابعة المطالبات",
        "en": "the demo data lists claim follow-up as one of its strengths",
        "he": "בנתוני ההדגמה טיפול בתביעות הוא אחת החוזקות שלה",
    },
    "installments": {
        "ar": "بالبيانات التجريبية بتتيح التقسيط عن طريق بنوك تجريبية",
        "en": "the demo data shows installment options through demo banks",
        "he": "בנתוני ההדגמה יש לה אפשרות לפריסת תשלומים דרך בנקי הדגמה",
    },
    "branch": {
        "ar": "بالبيانات التجريبية عندها فروع بأكتر من مدينة",
        "en": "the demo data shows branches in several cities",
        "he": "בנתוני ההדגמה יש לה סניפים בכמה ערים",
    },
    "digital": {
        "ar": "بالبيانات التجريبية عندها خدمات أونلاين",
        "en": "the demo data shows online services",
        "he": "בנתוני ההדגמה יש לה שירותים אונליין",
    },
}


def company_by_id(company_id):
    for company in COMPANIES:
        if company["id"] == company_id:
            return company
    return None


def companies_for(service):
    """Companies (from the synthetic list) that offer a service."""
    if service == "licensing":
        # Licensing is handled by the office; any compulsory insurer applies.
        service = "compulsory"
    return [c for c in COMPANIES if service in c["services"]]


def recommend(service, preference):
    """Pick the synthetic company whose listed strengths match a preference.

    This is a match on invented attributes, not a price or quality ranking.
    """
    candidates = companies_for(service) if service else list(COMPANIES)
    for company in candidates:
        if preference in company["strengths"]:
            return company
    return candidates[0] if candidates else None
