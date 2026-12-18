"""Optional language-model mode, tested with a fake model (no network, no key)."""

from conftest import HEADERS
from elite_avatar import create_demo_app


def _chat_with_fake_model(answer):
    calls = []

    def transport(payload):
        calls.append(payload)
        return answer

    app = create_demo_app(mode="llm", llm_transport=transport)
    c = app.test_client()
    conv = c.post("/elite-avatar/api/start", json={}, headers=HEADERS).get_json()["conversation_id"]

    def send(text):
        r = c.post("/elite-avatar/api/message", json={"conversation_id": conv, "text": text}, headers=HEADERS)
        return r.get_json()["reply"]

    return send, calls


def test_safe_model_answer_is_shown():
    send, calls = _chat_with_fake_model("ساعات الدوام بتختلف حسب الفرع، والموظف بيوضحلك.")
    reply = send("شو ساعات الدوام عندكم؟")
    assert "llm" in reply["flags"] and calls
    system = calls[0]["system"]
    assert "Never state a price" in system and "never claim to be human" in system


def test_model_answer_with_price_is_blocked():
    send, _ = _chat_with_fake_model("السعر تقريباً 1500 شيكل")
    reply = send("احكيلي عن شي عام")
    assert "llm_blocked" in reply["flags"]
    assert "1500" not in reply["text"]


def test_model_answer_with_promise_is_blocked():
    send, _ = _chat_with_fake_model("Don't worry, you're covered for that.")
    reply = send("tell me something general")
    assert "llm_blocked" in reply["flags"]


def test_price_cover_and_handoff_never_reach_the_model():
    send, calls = _chat_with_fake_model("should not be used")
    send("قديش السعر؟")
    send("is it covered?")
    send("بدي موظف")
    assert calls == []


def test_model_failure_falls_back_to_rules():
    def broken(payload):
        raise TimeoutError("no network")

    app = create_demo_app(mode="llm", llm_transport=broken)
    c = app.test_client()
    conv = c.post("/elite-avatar/api/start", json={}, headers=HEADERS).get_json()["conversation_id"]
    reply = c.post("/elite-avatar/api/message", json={"conversation_id": conv, "text": "سؤال عام"},
                   headers=HEADERS).get_json()["reply"]
    assert "fallback" in reply["flags"]


def test_llm_mode_without_key_stays_in_mock(monkeypatch):
    monkeypatch.delenv("ELITE_AVATAR_LLM_API_KEY", raising=False)
    app = create_demo_app(mode="llm")
    assert app.test_client().get("/elite-avatar/api/health").get_json()["mode"] == "mock"
