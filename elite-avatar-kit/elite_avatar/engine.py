"""Dialogue engine for the Elite AI avatar.

Order of checks for each customer message (first match wins):
  personal data -> hand-off already open -> accident -> "are you a bot?" ->
  ask for a human -> price -> cover -> service -> payment/issue ->
  company -> help me choose -> thanks / bye / greeting -> fallback (or LLM).
Every reply passes guardrails.check_reply() before it is returned.
"""

import re
import unicodedata
from dataclasses import asdict, dataclass, field

from . import guardrails, nlu
from . import synthetic_data as data
from .i18n import SEPARATOR, SUPPORTED_LANGS, chip_label, t

AVATAR_NAMES = {"ar": "نور", "en": "Noor", "he": "נור"}

_EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF\u200d\ufe0f]"
)


def speech_text(text):
    """Text for text-to-speech: no emoji, no symbols that TTS reads aloud."""
    s = _EMOJI.sub("", text)
    s = s.replace("«", "").replace("»", "").replace("“", "").replace("”", "")
    s = "".join(ch for ch in s if unicodedata.category(ch) != "So")
    return re.sub(r"\s+", " ", s).strip()


@dataclass
class Reply:
    text: str
    lang: str
    chips: list = field(default_factory=list)
    flags: list = field(default_factory=list)
    handoff: dict = None
    speak: str = ""

    def to_dict(self):
        d = asdict(self)
        d["speak"] = self.speak or speech_text(self.text)
        d["dir"] = "ltr" if self.lang == "en" else "rtl"
        return d


class Engine:
    def __init__(self, handoffs, llm=None, names=None):
        self.handoffs = handoffs
        self.llm = llm
        self.names = names or AVATAR_NAMES

    # ------------------------------------------------------------ helpers
    def name(self, lang):
        return self.names.get(lang, self.names["ar"])

    def _chip(self, chip_id, label):
        return {"id": chip_id, "label": label}

    def _service_chips(self, lang):
        chips = [self._chip("svc:" + k, v[lang]) for k, v in data.SERVICES.items()]
        chips.append(self._chip("handoff", chip_label("handoff", lang)))
        return chips

    def _company_chips(self, lang, service):
        chips = [self._chip("co:" + c["id"], c["name"][lang]) for c in data.companies_for(service)]
        chips.append(self._chip("help_choose", chip_label("help_choose", lang)))
        chips.append(self._chip("handoff", chip_label("handoff", lang)))
        return chips

    def _pref_chips(self, lang):
        chips = [self._chip("pref:" + k, v[lang]) for k, v in data.PREFERENCES.items()]
        chips.append(self._chip("handoff", chip_label("handoff", lang)))
        return chips

    def _handoff_only(self, lang):
        return [self._chip("handoff", chip_label("handoff", lang)),
                self._chip("restart", chip_label("restart", lang))]

    def _finish(self, conv, reply):
        problems = guardrails.check_reply(reply.text)
        if problems:
            reply = Reply(
                text=t("safe_fallback", conv.lang),
                lang=conv.lang,
                chips=self._handoff_only(conv.lang),
                flags=reply.flags + ["guardrail:" + p for p in problems],
            )
        conv.log("assistant", reply.text)
        return reply

    # ------------------------------------------------------------ public
    def start(self, conv):
        lang = conv.lang
        text = t("greeting", lang, name=self.name(lang))
        return self._finish(conv, Reply(text=text, lang=lang, chips=self._service_chips(lang),
                                        flags=["ai_disclosure"]))

    def handle(self, conv, text=None, action=None, lang_hint=None):
        if lang_hint in SUPPORTED_LANGS:
            conv.lang = lang_hint
        if action:
            return self._finish(conv, self._action(conv, action))
        text = (text or "").strip()
        conv.lang = nlu.detect_lang(text, fallback=conv.lang)
        lang = conv.lang

        pii = guardrails.find_pii(text)
        clean = guardrails.redact(text)
        conv.log("customer", clean)

        if pii:
            reply = Reply(text=t("pii_warning", lang), lang=lang,
                          chips=self._service_chips(lang), flags=["pii:" + k for k in pii])
            if conv.handoff_ticket:
                self.handoffs.add_message(conv.handoff_ticket, clean)
            return self._finish(conv, reply)

        if conv.handoff_ticket:
            self.handoffs.add_message(conv.handoff_ticket, clean)
            return self._finish(conv, Reply(
                text=t("handoff_queued", lang, ticket=conv.handoff_ticket, name=self.name(lang)),
                lang=lang,
                chips=[self._chip("resume", chip_label("resume", lang, name=self.name(lang)))],
                flags=["handoff_queued"],
            ))

        return self._finish(conv, self._understand(conv, clean))

    # ------------------------------------------------------------ actions
    def _action(self, conv, action):
        lang = conv.lang
        kind, _, value = action.partition(":")
        if kind == "svc" and value in data.SERVICES:
            return self._service(conv, value)
        if kind == "co" and data.company_by_id(value):
            return self._select_company(conv, value)
        if kind == "pref" and value in data.PREFERENCES:
            return self._recommend(conv, value)
        if kind == "lang" and value in SUPPORTED_LANGS:
            conv.lang = value
            return Reply(text=t("greeting", value, name=self.name(value)), lang=value,
                         chips=self._service_chips(value), flags=["ai_disclosure", "lang_switch"])
        if action == "help_choose":
            conv.awaiting = "preference"
            return Reply(text=t("help_choose_ask", lang), lang=lang, chips=self._pref_chips(lang),
                         flags=["help_choose"])
        if action == "yes_continue" and conv.recommended:
            return self._select_company(conv, conv.recommended)
        if action == "other_companies":
            service = conv.service or "compulsory"
            return self._service(conv, service, explain=False)
        if action == "handoff":
            return self._handoff(conv, "customer_request")
        if action == "resume":
            conv.handoff_ticket = None
            return Reply(text=t("resumed", lang), lang=lang, chips=self._service_chips(lang))
        if action == "restart":
            conv.service = conv.company = conv.awaiting = conv.recommended = None
            conv.fallbacks = 0
            return Reply(text=t("restart", lang), lang=lang, chips=self._service_chips(lang))
        return self._fallback(conv, "")

    # ------------------------------------------------------------ understanding
    def _understand(self, conv, text):
        lang = conv.lang
        found = nlu.intents(text)
        services = nlu.services_in(found)
        company = nlu.company_in(text)

        if "accident" in found:
            return Reply(text=t("accident", lang), lang=lang, chips=self._handoff_only(lang),
                         flags=["accident"])
        if "identity" in found:
            return Reply(text=t("identity_ai", lang, name=self.name(lang)), lang=lang,
                         chips=self._service_chips(lang), flags=["ai_disclosure"])
        if "handoff" in found:
            return self._handoff(conv, "customer_request")
        if "restart" in found:
            return self._action(conv, "restart")

        if "price" in found:
            if services:
                conv.service = services[0]
            chips = (self._company_chips(lang, conv.service) if conv.service in data.PRODUCT_SERVICES
                     else self._service_chips(lang))
            return Reply(text=t("price_refusal", lang), lang=lang, chips=chips, flags=["price_refusal"])

        if "coverage" in found:
            text_out = t("coverage_refusal", lang)
            if services:
                conv.service = services[0]
                text_out += " " + t("svc_" + services[0], lang)
            chips = (self._company_chips(lang, conv.service) if conv.service in data.PRODUCT_SERVICES
                     else self._service_chips(lang))
            return Reply(text=text_out, lang=lang, chips=chips, flags=["coverage_refusal"])

        products = [x for x in services if x in data.PRODUCT_SERVICES]
        if len(products) >= 2 and not company:
            conv.service = None
            parts = [t("svc_" + x, lang) for x in products[:3]] + [t("pick_one", lang)]
            chips = [self._chip("svc:" + x, data.SERVICES[x][lang]) for x in products[:3]]
            chips.append(self._chip("handoff", chip_label("handoff", lang)))
            return Reply(text=" ".join(parts), lang=lang, chips=chips, flags=["compare"])

        if services:
            reply = self._service(conv, services[0])
            if company and data.company_by_id(company) and services[0] in data.PRODUCT_SERVICES:
                return self._select_company(conv, company)
            return reply

        if "payment" in found:
            return Reply(text=t("no_issue_no_pay", lang), lang=lang,
                         chips=self._service_chips(lang), flags=["no_issue_no_pay"])

        if company:
            return self._select_company(conv, company)

        if "help_choose" in found:
            return self._action(conv, "help_choose")
        if "insure" in found:
            chips = [self._chip("svc:" + x, data.SERVICES[x][lang]) for x in data.PRODUCT_SERVICES]
            chips.append(self._chip("handoff", chip_label("handoff", lang)))
            return Reply(text=t("which_service", lang), lang=lang, chips=chips, flags=["which_service"])
        if conv.awaiting == "confirm_recommend" and re.search(r"\b(اه|ايوه|اكيد|نعم|تمام|yes|ok|okay|sure|כן|בטח)\b", nlu.normalize(text)):
            return self._action(conv, "yes_continue")
        if "thanks" in found:
            return Reply(text=t("thanks", lang), lang=lang, chips=self._service_chips(lang))
        if "bye" in found:
            return Reply(text=t("bye", lang), lang=lang, chips=[])
        if "greeting" in found:
            return Reply(text=t("greeting", lang, name=self.name(lang)), lang=lang,
                         chips=self._service_chips(lang), flags=["ai_disclosure"])
        return self._fallback(conv, text)

    # ------------------------------------------------------------ steps
    def _service(self, conv, service, explain=True):
        lang = conv.lang
        conv.service = service
        conv.company = None
        conv.awaiting = None
        conv.fallbacks = 0
        label = data.SERVICES[service][lang]
        parts = [t("svc_" + service, lang)] if explain else []
        if service == "licensing":
            parts.append(t("licensing_next", lang))
            chips = [self._chip("svc:compulsory", data.SERVICES["compulsory"][lang]),
                     self._chip("handoff", chip_label("handoff", lang))]
            return Reply(text=" ".join(parts), lang=lang, chips=chips, flags=["service:licensing"])
        if service == "installments":
            banks = SEPARATOR[lang].join(b[lang] for b in data.DEMO_BANKS)
            parts.append(t("installment_banks", lang, banks=banks))
        companies = SEPARATOR[lang].join(c["name"][lang] for c in data.companies_for(service))
        parts.append(t("companies_for_service", lang, service=label, companies=companies))
        return Reply(text=" ".join(parts), lang=lang, chips=self._company_chips(lang, service),
                     flags=["service:" + service])

    def _select_company(self, conv, company_id):
        lang = conv.lang
        company = data.company_by_id(company_id)
        if not conv.service:
            conv.recommended = company_id
            return Reply(text=t("ask_service_first", lang), lang=lang,
                         chips=self._service_chips(lang), flags=["ask_service_first"])
        if conv.service == "licensing":
            conv.service = "compulsory"
        conv.company = company_id
        conv.awaiting = None
        text = t("company_selected", lang, service=data.SERVICES[conv.service][lang],
                 company=company["name"][lang], blurb=company["blurb"][lang])
        chips = [self._chip("handoff", chip_label("handoff", lang)),
                 self._chip("svc:installments", data.SERVICES["installments"][lang]),
                 self._chip("restart", chip_label("restart", lang))]
        return Reply(text=text, lang=lang, chips=chips, flags=["company_selected"])

    def _recommend(self, conv, preference):
        lang = conv.lang
        service = conv.service if conv.service in data.PRODUCT_SERVICES else None
        company = data.recommend(service, preference)
        conv.recommended = company["id"]
        conv.awaiting = "confirm_recommend"
        reason = data.STRENGTH_REASON[preference][lang]
        chips = [self._chip("yes_continue", chip_label("yes_continue", lang)),
                 self._chip("other_companies", chip_label("other_companies", lang)),
                 self._chip("handoff", chip_label("handoff", lang))]
        return Reply(text=t("recommend", lang, company=company["name"][lang], reason=reason),
                     lang=lang, chips=chips, flags=["recommend"])

    def _handoff(self, conv, reason):
        lang = conv.lang
        ticket = self.handoffs.open(conv, reason=reason)
        conv.handoff_ticket = ticket["ref"]
        return Reply(
            text=t("handoff_done", lang, ticket=ticket["ref"]),
            lang=lang,
            chips=[self._chip("resume", chip_label("resume", lang, name=self.name(lang)))],
            flags=["handoff"],
            handoff={"ref": ticket["ref"], "status": ticket["status"], "demo": True},
        )

    def _fallback(self, conv, text):
        lang = conv.lang
        if self.llm and text:
            answer = self.llm(conv, text, self.name(lang))
            if answer and guardrails.is_safe(answer):
                conv.fallbacks = 0
                return Reply(text=answer, lang=lang, chips=self._service_chips(lang), flags=["llm"])
            if answer:
                return Reply(text=t("safe_fallback", lang), lang=lang,
                             chips=self._handoff_only(lang), flags=["llm_blocked"])
        conv.fallbacks += 1
        if conv.fallbacks >= 2:
            return Reply(text=t("fallback_repeat", lang), lang=lang,
                         chips=self._handoff_only(lang), flags=["fallback_repeat"])
        return Reply(text=t("fallback", lang), lang=lang, chips=self._service_chips(lang),
                     flags=["fallback"])
