"""WhatsApp hand-off notice: dry run by default, no personal data, never blocks the customer."""

import re

from conftest import HEADERS
from elite_avatar import create_demo_app, state
from elite_avatar.notify import parse_numbers


def _handoff(app, first_text="بدي تأمين شامل"):
    c = app.test_client()
    conv = c.post("/elite-avatar/api/start", json={}, headers=HEADERS).get_json()["conversation_id"]
    c.post("/elite-avatar/api/message", json={"conversation_id": conv, "text": first_text}, headers=HEADERS)
    r = c.post("/elite-avatar/api/handoff", json={"conversation_id": conv}, headers=HEADERS)
    assert r.status_code == 200
    return r.get_json()["reply"]["handoff"]["ref"]


def test_dry_run_by_default_sends_nothing(app):
    sent = []
    app = create_demo_app(wa_transport=sent.append, wa_synchronous=True)
    ref = _handoff(app)
    assert sent == []                                   # nothing left the server
    body = state.notifier.outbox[-1]["text"]["body"]
    assert ref in body and "تأمين شامل" in body


def test_live_mode_sends_to_each_office_number(app, monkeypatch):
    monkeypatch.setenv("ELITE_AVATAR_WA_DRY_RUN", "0")
    monkeypatch.setenv("ELITE_AVATAR_WA_TOKEN", "server-side-token")
    monkeypatch.setenv("ELITE_AVATAR_WA_PHONE_ID", "1234567890")
    monkeypatch.setenv("ELITE_AVATAR_WA_TO", "970599000001, +972 54 000 0002")
    sent = []
    app = create_demo_app(wa_transport=sent.append, wa_synchronous=True)
    _handoff(app)
    assert [p["to"] for p in sent] == ["970599000001", "972540000002"]


def test_template_payload_when_configured(app, monkeypatch):
    monkeypatch.setenv("ELITE_AVATAR_WA_TEMPLATE", "elite_handoff")
    app = create_demo_app(wa_synchronous=True)
    _handoff(app)
    p = state.notifier.outbox[-1]
    assert p["type"] == "template" and p["template"]["name"] == "elite_handoff"


def test_notice_has_no_customer_words_unless_switched_on(app, monkeypatch):
    app = create_demo_app(wa_synchronous=True)
    _handoff(app, first_text="اسمي فلان وبدي تأمين شامل")
    assert "فلان" not in state.notifier.outbox[-1]["text"]["body"]

    monkeypatch.setenv("ELITE_AVATAR_WA_INCLUDE_TRANSCRIPT", "1")
    app = create_demo_app(wa_synchronous=True)
    _handoff(app, first_text="تلفوني 0599123456 وبدي تأمين شامل")
    body = state.notifier.outbox[-1]["text"]["body"]
    assert "[number]" in body and "0599123456" not in body


def test_whatsapp_failure_does_not_break_the_handoff(app, monkeypatch):
    monkeypatch.setenv("ELITE_AVATAR_WA_DRY_RUN", "0")
    monkeypatch.setenv("ELITE_AVATAR_WA_TOKEN", "t")
    monkeypatch.setenv("ELITE_AVATAR_WA_PHONE_ID", "1")
    monkeypatch.setenv("ELITE_AVATAR_WA_TO", "970599000001")

    def down(payload):
        raise TimeoutError("whatsapp down")

    app = create_demo_app(wa_transport=down, wa_synchronous=True)
    assert re.fullmatch(r"DEMO-[A-Z0-9]{6}", _handoff(app))


def test_local_numbers_are_refused():
    good, bad = parse_numbers("0599123456, 970599123456")
    assert good == ["970599123456"] and bad == ["0599123456"]
