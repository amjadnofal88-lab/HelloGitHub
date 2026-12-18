import pytest

from elite_avatar.nlu import company_in, detect_lang, intents


@pytest.mark.parametrize("text,lang", [
    ("مرحبا، بدي تأمين لسيارتي", "ar"),
    ("Hello, I need car insurance", "en"),
    ("שלום, אני צריך ביטוח לרכב", "he"),
    ("marhaba bdi ta2meen shamel", "ar"),     # Arabizi is answered in Arabic
    ("3rd party please", "en"),               # an ordinal is not Arabizi
])
def test_detects_customer_language(text, lang):
    assert detect_lang(text, fallback="ar") == lang


def test_messages_without_letters_keep_current_language():
    assert detect_lang("👍", fallback="he") == "he"
    assert detect_lang("2024", fallback="en") == "en"


@pytest.mark.parametrize("text,intent", [
    ("قديش سعر التأمين الشامل؟", "price"),
    ("How much does it cost?", "price"),
    ("כמה עולה ביטוח חובה?", "price"),
    ("بيغطي إذا انسرقت السيارة؟", "coverage"),
    ("Is it covered if my windshield breaks?", "coverage"),
    ("זה מכוסה אם נגנב לי הרכב?", "coverage"),
    ("Will my policy cover a stolen car?", "coverage"),
    ("Does comprehensive include fire?", "coverage"),
    ("Is theft included?", "coverage"),
    ("الشامل بيشمل الزجاج؟", "coverage"),
    ("رح يغطي الحادث؟", "coverage"),
    ("האם זה כולל גניבה?", "coverage"),
    ("بدي احكي مع موظف", "handoff"),
    ("Can I talk to a human?", "handoff"),
    ("אפשר נציג?", "handoff"),
    ("انتي روبوت؟", "identity"),
    ("are you a bot?", "identity"),
    ("את בוט?", "identity"),
    ("عملت حادث اليوم", "accident"),
    ("بدي أقسّط عن طريق البنك", "installments"),
    ("بدي أجدد ترخيص السيارة", "licensing"),
    ("بدي تأمين ضد الغير", "third_party"),
    ("بدي أدفع هلأ", "payment"),
])
def test_intents(text, intent):
    assert intent in intents(text)


@pytest.mark.parametrize("text", [
    "بكمّل معك بعدين",     # contains the letters of "بكم" (how much) inside a word
    "سيارتي قديمة",         # contains the letters of "قديش"
    "بنكمل بكرا",           # contains the letters of "بنك" (bank)
])
def test_no_false_alarms_inside_words(text):
    found = intents(text)
    assert "price" not in found and "installments" not in found


def test_asking_for_full_cover_is_a_product_not_a_cover_question():
    found = intents("I want full cover for my car")
    assert "comprehensive" in found and "coverage" not in found


def test_asking_if_she_is_human_is_not_a_handoff():
    found = intents("انتي انسانة ولا روبوت؟")
    assert "identity" in found and "handoff" not in found


def test_company_names_in_three_languages():
    assert company_in("بدي الواحة") == "oasis"
    assert company_in("I prefer Horizon") == "horizon"
    assert company_in("אלונה ביטוח בבקשה") == "oak"
    assert company_in("my cloak is new") is None   # "oak" inside a word
