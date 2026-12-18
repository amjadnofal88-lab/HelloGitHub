import string

import pytest

from elite_avatar import guardrails
from elite_avatar.i18n import CHIP_LABELS, SUPPORTED_LANGS, T


def _fill(template):
    names = [f[1] for f in string.Formatter().parse(template) if f[1]]
    sample = {
        "name": "نور", "ticket": "DEMO-AB12CD", "service": "تأمين شامل",
        "companies": "الأفق للتأمين (تجريبية)", "company": "الواحة للتأمين (تجريبية)",
        "reason": "سبب تجريبي", "blurb": "وصف تجريبي", "banks": "بنك السهل (تجريبي)",
    }
    return template.format(**{n: sample[n] for n in names})


@pytest.mark.parametrize("key", sorted(T))
@pytest.mark.parametrize("lang", SUPPORTED_LANGS)
def test_every_reply_text_is_safe(key, lang):
    text = _fill(T[key][lang])
    assert guardrails.check_reply(text) == [], (key, lang, text)


@pytest.mark.parametrize("key", sorted(CHIP_LABELS))
@pytest.mark.parametrize("lang", SUPPORTED_LANGS)
def test_every_button_label_is_safe(key, lang):
    assert guardrails.is_safe(_fill(CHIP_LABELS[key][lang]))


@pytest.mark.parametrize("text", [
    "السعر 1200 شيكل بالسنة",
    "القسط بيطلع ألف دينار",
    "It costs $300 per year",
    "You get 10% off",
    "המחיר 500 ש״ח",
    "بتقدر تقسطها على ١٢ دفعة",
])
def test_blocks_prices_amounts_and_figures(text):
    assert not guardrails.is_safe(text)


@pytest.mark.parametrize("text", [
    "أكيد مغطى، لا تقلق",
    "الموافقة مضمون من البنك",
    "Don't worry, you're covered",
    "Your loan will be approved",
    "We guarantee the claim",
    "אל דאגה, אתה מכוסה",
])
def test_blocks_promises_of_cover_or_approval(text):
    assert "promise" in guardrails.check_reply(text)


@pytest.mark.parametrize("text", [
    "أنا موظفة بالشركة",
    "I'm a human, not a bot",
    "אני בן אדם",
])
def test_blocks_claiming_to_be_human(text):
    assert "claims_human" in guardrails.check_reply(text)


def test_allows_emergency_numbers_and_demo_reference():
    assert guardrails.is_safe("اتصل بالإسعاف 101 أو الشرطة 100. رقم الطلب DEMO-X1Y2Z3")


@pytest.mark.parametrize("text,kind", [
    ("هويتي 401234567", "id_number"),
    ("رقمي 0599 123 456", "phone"),
    ("+970 599 123 456", "phone"),
    ("بطاقتي 4111 1111 1111 1111", "card_number"),
    ("IBAN PS92 PALS 0000 0000 0400 1234 5678 0", "iban"),
    ("ايميلي test@example.com", "email"),
    ("هويتي ٤٠١٢٣٤٥٦٧", "id_number"),   # Arabic-Indic digits
])
def test_finds_personal_data(text, kind):
    assert kind in guardrails.find_pii(text)


def test_redaction_removes_numbers_and_emails():
    out = guardrails.redact("هويتي 401234567 وبطاقتي 4111-1111-1111-1111 وايميلي a@b.co")
    assert "401234567" not in out and "4111" not in out and "a@b.co" not in out
    assert "[number]" in out and "[email]" in out


def test_ordinary_short_numbers_are_not_personal_data():
    assert guardrails.find_pii("سيارتي موديل 2019 وعندي ولدين") == []
