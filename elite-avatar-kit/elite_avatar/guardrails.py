"""Safety checks on what the customer sends and on what the avatar says.

Input side: personal data (ID, card, IBAN, phone, e-mail) is redacted before
anything is stored, and the customer is asked not to send it.

Output side: every reply is checked before it leaves the server. A reply that
contains a price or amount, promises cover or approval, or claims to be a
human is replaced by a safe text. This matters most when the optional
language model is switched on, because its text is not written by us.
"""

import re

from .nlu import to_ascii_digits

# ---------------------------------------------------------------- input side
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_IBAN = re.compile(r"\b(PS|IL|JO)\d{2}[A-Z0-9 ]{10,30}\b", re.IGNORECASE)
_DIGIT_RUN = re.compile(r"(?<!\d)(?:\d[\s\-.]?){8,22}\d(?!\d)")


def find_pii(text):
    """Kinds of personal data found in a message (empty list if none)."""
    s = to_ascii_digits(text or "")
    kinds = []
    if _EMAIL.search(s):
        kinds.append("email")
    if _IBAN.search(s):
        kinds.append("iban")
    for m in _DIGIT_RUN.finditer(s):
        digits = re.sub(r"\D", "", m.group(0))
        if len(digits) == 9:
            kinds.append("id_number")
        elif len(digits) == 10 and digits.startswith("05"):
            kinds.append("phone")
        elif len(digits) in (12, 13) and digits.startswith(("970", "972")):
            kinds.append("phone")
        elif 13 <= len(digits) <= 19:
            kinds.append("card_number")
        elif len(digits) >= 9:
            kinds.append("long_number")
    return sorted(set(kinds))


def redact(text):
    """Replace personal data with placeholders before storing a message."""
    s = to_ascii_digits(text or "")
    s = _EMAIL.sub("[email]", s)
    s = _IBAN.sub("[iban]", s)

    def _num(m):
        digits = re.sub(r"\D", "", m.group(0))
        return "[number]" if len(digits) >= 9 else m.group(0)

    return _DIGIT_RUN.sub(_num, s)


# --------------------------------------------------------------- output side
# Tokens that may contain digits on purpose: emergency numbers and demo refs.
_ALLOWED_NUMBERS = re.compile(r"\b(101|100|102)\b|DEMO-[A-Z0-9]{6}")

_CURRENCY = re.compile(
    r"(₪|\$|€|£|%|٪|\bNIS\b|\bILS\b|\bJOD\b|\bUSD\b|\bshekels?\b|\bdollars?\b|"
    r"شيكل|شيقل|شواكل|دينار|دولار|ש\"ח|ש״ח|שקל|שקלים|דולר|דינר)",
    re.IGNORECASE,
)

_NUMBER_WORDS = re.compile(
    r"(\bألف\b|\bالف\b|\bآلاف\b|\bمية\b|\bمئة\b|\bمئات\b|\bhundred\b|\bthousand\b|"
    r"אלף|אלפים|מאות)",
    re.IGNORECASE,
)

_PROMISES = re.compile(
    r"(مضمون|بنضمنلك|بضمنلك|بنضمن لك|أكيد مغطى|اكيد مغطى|أكيد بتغطي|اكيد بتغطي|"
    r"رح تتغطى|حتتغطى|أكيد رح يوافق|اكيد رح يوافق|موافقة مضمونة|"
    r"\bguarantee[sd]?\b|\bwe guarantee\b|\byou(?:'re| are) (?:fully )?covered\b|"
    r"\bit(?:'s| is) covered\b|\bdefinitely covered\b|\bwill be covered\b|"
    r"\bwill be approved\b|\bapproval is certain\b|"
    r"מובטח לך|בטוח שמכוסה|אתה מכוסה|את מכוסה|זה מכוסה|יאושר בוודאות|אנחנו מבטיחים)",
    re.IGNORECASE,
)

_CLAIMS_HUMAN = re.compile(
    r"(أنا موظفة|انا موظفة|أنا إنسانة|انا انسانة|أنا بشرية|انا بشرية|أنا مش ذكاء|"
    r"\bI am (a )?human\b|\bI'm (a )?human\b|\bI am a real person\b|\bI'm a real person\b|"
    r"\bI am not an? (AI|bot)\b|\bI'm not an? (AI|bot)\b|"
    r"אני בן אדם|אני בת אדם|אני נציגה אנושית|אני לא בוט)",
    re.IGNORECASE,
)


def check_reply(text):
    """Return a list of rule names the reply breaks (empty list = safe)."""
    problems = []
    s = to_ascii_digits(text or "")
    without_allowed = _ALLOWED_NUMBERS.sub("", s)
    if re.search(r"\d", without_allowed):
        problems.append("number")
    if _CURRENCY.search(s) or _NUMBER_WORDS.search(s):
        problems.append("price")
    if _PROMISES.search(s):
        problems.append("promise")
    if _CLAIMS_HUMAN.search(s):
        problems.append("claims_human")
    return problems


def is_safe(text):
    return not check_reply(text)
