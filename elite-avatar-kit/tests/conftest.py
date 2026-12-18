import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from elite_avatar import create_demo_app, state  # noqa: E402

HEADERS = {"X-Elite-Avatar": "1"}


@pytest.fixture()
def app(monkeypatch):
    monkeypatch.setenv("ELITE_AVATAR_MODE", "mock")
    for name in list(os.environ):
        if name.startswith("ELITE_AVATAR_") and name != "ELITE_AVATAR_MODE":
            monkeypatch.delenv(name, raising=False)
    application = create_demo_app()
    application.config["TESTING"] = True
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def chat(client):
    """Start a conversation and return a function that sends text or actions."""
    res = client.post("/elite-avatar/api/start", json={"lang": "ar"}, headers=HEADERS)
    assert res.status_code == 200
    conv_id = res.get_json()["conversation_id"]

    def send(text=None, action=None, lang=None):
        body = {"conversation_id": conv_id}
        if action:
            body["action"] = action
        else:
            body["text"] = text
        if lang:
            body["lang"] = lang
        r = client.post("/elite-avatar/api/message", json=body, headers=HEADERS)
        assert r.status_code == 200, r.get_json()
        return r.get_json()["reply"]

    send.conversation_id = conv_id
    send.state = state
    return send
