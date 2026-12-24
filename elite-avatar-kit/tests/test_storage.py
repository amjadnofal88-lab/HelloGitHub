"""SQLite storage: shared between workers, survives restarts, keeps only redacted text."""

import sqlite3
import time

from conftest import HEADERS
from elite_avatar import create_demo_app, state
from elite_avatar.store import SqliteConversationStore, build_stores


def test_two_workers_share_conversations(tmp_path):
    db = str(tmp_path / "ea.sqlite3")
    worker_a, _ = build_stores(db_path=db)
    worker_b, _ = build_stores(db_path=db)
    conv = worker_a.create("he")
    conv.service = "comprehensive"
    conv.log("customer", "שלום")
    worker_a.save(conv)
    seen = worker_b.get(conv.id)
    assert seen.lang == "he" and seen.service == "comprehensive" and seen.transcript[0]["text"] == "שלום"


def test_idle_conversations_expire(tmp_path):
    store = SqliteConversationStore(str(tmp_path / "ea.sqlite3"), ttl_seconds=1)
    conv = store.create()
    time.sleep(1.2)
    assert store.get(conv.id) is None


def test_full_chat_and_handoff_survive_a_restart(tmp_path, monkeypatch):
    db = str(tmp_path / "ea.sqlite3")
    c = create_demo_app(db_path=db).test_client()
    conv = c.post("/elite-avatar/api/start", json={}, headers=HEADERS).get_json()["conversation_id"]
    c.post("/elite-avatar/api/message", json={"conversation_id": conv, "text": "بدي تأمين شامل"}, headers=HEADERS)
    ref = c.post("/elite-avatar/api/handoff", json={"conversation_id": conv},
                 headers=HEADERS).get_json()["reply"]["handoff"]["ref"]

    c2 = create_demo_app(db_path=db).test_client()          # the app restarts
    r = c2.post("/elite-avatar/api/message", json={"conversation_id": conv, "text": "وينكم؟"}, headers=HEADERS)
    assert r.status_code == 200 and "handoff_queued" in r.get_json()["reply"]["flags"]
    ticket = state.handoffs.get(ref)
    assert ticket["service"] == "comprehensive" and ticket["messages_after_handoff"] == ["وينكم؟"]


def test_database_holds_no_personal_numbers(tmp_path):
    db = str(tmp_path / "ea.sqlite3")
    c = create_demo_app(db_path=db).test_client()
    conv = c.post("/elite-avatar/api/start", json={}, headers=HEADERS).get_json()["conversation_id"]
    c.post("/elite-avatar/api/message", json={"conversation_id": conv,
                                              "text": "هويتي 401234567 وبطاقتي 4111 1111 1111 1111"},
           headers=HEADERS)
    c.post("/elite-avatar/api/handoff", json={"conversation_id": conv}, headers=HEADERS)
    with sqlite3.connect(db) as raw:
        dump = "\n".join(raw.iterdump())
    assert "401234567" not in dump and "4111" not in dump
