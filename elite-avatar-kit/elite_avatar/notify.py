"""Tell the office on WhatsApp when a customer asks for a human.

Uses the WhatsApp Cloud API from the server. DRY RUN by default: the message
is only written to the log and kept in memory, nothing is sent.

Settings (environment variables, server side only):
  ELITE_AVATAR_WA_DRY_RUN     "1" (default) = log only; "0" = really send
  ELITE_AVATAR_WA_TOKEN       Cloud API access token        (never sent to the browser)
  ELITE_AVATAR_WA_PHONE_ID    sending phone-number ID from Meta
  ELITE_AVATAR_WA_TO          office number(s), international digits only,
                              comma separated, e.g. 970599000000,972541234567
  ELITE_AVATAR_WA_TEMPLATE    approved template name (needed for messages
                              outside the 24-hour service window); its body
                              must take one parameter: the summary text
  ELITE_AVATAR_WA_TEMPLATE_LANG  template language code (default "ar")
  ELITE_AVATAR_WA_INCLUDE_TRANSCRIPT  "1" to add the last customer lines
                              (already redacted); default "0" = reference only
  ELITE_AVATAR_WA_API_VERSION Graph API version (default "v21.0")
"""

import json
import logging
import os
import re
import threading
import urllib.error
import urllib.request

from . import synthetic_data as data

log = logging.getLogger("elite_avatar.notify")

_INTL = re.compile(r"^[1-9]\d{10,14}$")
LANG_NAMES = {"ar": "عربي", "en": "English", "he": "עברית"}


def _env(name, default=""):
    return os.environ.get(name, default).strip()


def parse_numbers(raw):
    """International numbers only; local '05…' numbers are rejected on purpose,
    because 05 can be a Palestinian (+970) or an Israeli (+972) line."""
    good, bad = [], []
    for part in (raw or "").split(","):
        digits = re.sub(r"[\s\-+()]", "", part)
        if not digits:
            continue
        (good if _INTL.match(digits) else bad).append(digits)
    return good, bad


def summary_text(ticket, include_transcript=False):
    lang = ticket.get("lang") or "ar"
    service = data.SERVICES.get(ticket.get("service") or "", {}).get("ar", "غير محدد")
    company = data.company_by_id(ticket.get("company") or "")
    company = company["name"]["ar"] if company else "غير محددة"
    lines = [
        "طلب تحويل لموظف من نور (المساعدة الرقمية)",
        f"رقم الطلب: {ticket['ref']}",
        f"الخدمة: {service}",
        f"الشركة: {company}",
        f"لغة العميل: {LANG_NAMES.get(lang, lang)}",
    ]
    if include_transcript:
        said = [m["text"] for m in ticket.get("transcript", []) if m.get("who") == "customer"][-3:]
        for text in said:
            lines.append("• " + text[:200])
    if ticket.get("demo"):
        lines.append("(نسخة تجريبية: بيانات وهمية)")
    return "\n".join(lines)


class WhatsAppNotifier:
    def __init__(self, transport=None, synchronous=False):
        self.dry_run = _env("ELITE_AVATAR_WA_DRY_RUN", "1") != "0"
        self.token = _env("ELITE_AVATAR_WA_TOKEN")
        self.phone_id = _env("ELITE_AVATAR_WA_PHONE_ID")
        self.to, bad = parse_numbers(_env("ELITE_AVATAR_WA_TO"))
        if bad:
            log.warning("ELITE_AVATAR_WA_TO: ignored %d number(s) not in international format", len(bad))
        self.template = _env("ELITE_AVATAR_WA_TEMPLATE")
        self.template_lang = _env("ELITE_AVATAR_WA_TEMPLATE_LANG", "ar")
        self.include_transcript = _env("ELITE_AVATAR_WA_INCLUDE_TRANSCRIPT", "0") == "1"
        self.version = _env("ELITE_AVATAR_WA_API_VERSION", "v21.0")
        self.transport = transport
        self.synchronous = synchronous
        self.outbox = []  # what was (or would have been) sent, for tests and the log

    @property
    def live(self):
        return (not self.dry_run) and bool(self.token and self.phone_id and self.to)

    def payload_for(self, number, text):
        if self.template:
            return {
                "messaging_product": "whatsapp", "to": number, "type": "template",
                "template": {
                    "name": self.template, "language": {"code": self.template_lang},
                    "components": [{"type": "body", "parameters": [{"type": "text", "text": text}]}],
                },
            }
        return {"messaging_product": "whatsapp", "to": number, "type": "text",
                "text": {"preview_url": False, "body": text}}

    def __call__(self, ticket):
        text = summary_text(ticket, self.include_transcript)
        targets = self.to or ["<office-number-not-set>"]
        payloads = [self.payload_for(n, text) for n in targets]
        self.outbox.extend(payloads)
        del self.outbox[:-100]
        if not self.live:
            log.info("WhatsApp DRY RUN for %s -> %d recipient(s)", ticket["ref"], len(payloads))
            return
        if self.synchronous:
            self._send_all(payloads)
        else:
            threading.Thread(target=self._send_all, args=(payloads,), daemon=True).start()

    def _send_all(self, payloads):
        for p in payloads:
            try:
                self._send(p)
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                # The ticket is already saved; staff still see it even if WhatsApp fails.
                log.warning("WhatsApp send failed for %s: %s", p.get("to", "?")[-4:], exc)

    def _send(self, payload):
        if self.transport:
            return self.transport(payload)
        url = f"https://graph.facebook.com/{self.version}/{self.phone_id}/messages"
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), method="POST",
            headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))


def build_notifier(transport=None, synchronous=False):
    return WhatsAppNotifier(transport=transport, synchronous=synchronous)
