"""Optional server-side language model for free-form questions.

OFF by default (ELITE_AVATAR_MODE=mock). When switched on:
  * the API key is read from the server environment only
    (ELITE_AVATAR_LLM_API_KEY) and is never sent to the browser;
  * the model only answers messages the rule engine did not recognise;
    price, cover, payment, accident and hand-off requests never reach it;
  * every answer still passes guardrails.check_reply() before it is shown.
"""

import json
import logging
import os
import urllib.error
import urllib.request

log = logging.getLogger("elite_avatar.llm")

SYSTEM_PROMPT = """You are {name}, the AI assistant of Elite Insurance (النخبة للتأمين), an insurance
brokerage in Palestine. This is a DEMO that uses fake data.

Rules you must always follow:
1. Say you are an AI assistant if asked; never claim to be human.
2. Answer in the customer's language: Palestinian Arabic dialect (not formal Arabic),
   English, or Hebrew. Current language: {lang}.
3. Never state a price, amount, percentage, number of installments or any figure.
4. Never promise that a case is covered, that a claim will be paid or that a bank will
   approve anything. Explain in general terms and say the policy wording decides.
5. Never ask for ID numbers, card numbers, bank details or phone numbers.
6. The demo cannot issue policies, take payments or contact anyone.
7. If unsure, offer to pass the customer to a human agent.
8. Keep answers short: at most three sentences. No markdown, no lists.
"""

LANG_NAMES = {"ar": "Palestinian Arabic", "en": "English", "he": "Hebrew"}


class AnthropicClient:
    """Minimal Messages API client using only the standard library."""

    def __init__(self, api_key, model, timeout=12, transport=None):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.transport = transport  # tests inject a fake here

    def complete(self, system, messages, max_tokens=300):
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
        }
        if self.transport:
            return self.transport(payload)
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "content-type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        parts = [b.get("text", "") for b in body.get("content", []) if b.get("type") == "text"]
        return "".join(parts).strip()


def build_llm(mode=None, transport=None):
    """Return a callable(conv, text, name) -> str|None, or None when off."""
    mode = (mode or os.environ.get("ELITE_AVATAR_MODE", "mock")).lower()
    if mode != "llm":
        return None
    api_key = os.environ.get("ELITE_AVATAR_LLM_API_KEY", "")
    model = os.environ.get("ELITE_AVATAR_LLM_MODEL", "claude-sonnet-5-5")
    if not api_key and transport is None:
        log.warning("ELITE_AVATAR_MODE=llm but ELITE_AVATAR_LLM_API_KEY is empty; staying in mock mode")
        return None
    client = AnthropicClient(api_key, model, transport=transport)

    def answer(conv, text, name):
        history = []
        for line in conv.transcript[-8:]:
            role = "user" if line["who"] == "customer" else "assistant"
            if history and history[-1]["role"] == role:
                history[-1]["content"] += "\n" + line["text"]
            else:
                history.append({"role": role, "content": line["text"]})
        if not history or history[-1]["role"] != "user":
            history.append({"role": "user", "content": text})
        if history[0]["role"] != "user":
            history = history[1:]
        system = SYSTEM_PROMPT.format(name=name, lang=LANG_NAMES.get(conv.lang, "Palestinian Arabic"))
        try:
            return client.complete(system, history)
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
            log.warning("LLM call failed: %s", exc)
            return None

    return answer
