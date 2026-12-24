"""Server voice: off by default, voices only the last reply, key stays on the server."""

from conftest import HEADERS
from elite_avatar import create_demo_app, state
from elite_avatar.tts import TTSError


def _start(c):
    return c.post("/elite-avatar/api/start", json={}, headers=HEADERS).get_json()


def test_off_by_default(client):
    j = _start(client)
    assert j["tts"] is False
    r = client.post("/elite-avatar/api/tts", json={"conversation_id": j["conversation_id"]}, headers=HEADERS)
    assert r.status_code == 404


def test_tone_provider_returns_audio(app):
    c = create_demo_app(tts_provider="tone").test_client()
    j = _start(c)
    assert j["tts"] is True
    r = c.post("/elite-avatar/api/tts", json={"conversation_id": j["conversation_id"]}, headers=HEADERS)
    assert r.status_code == 200 and r.mimetype == "audio/wav" and r.data[:4] == b"RIFF"


def test_only_the_last_reply_is_voiced_never_browser_text(monkeypatch):
    spoken = []

    def fake_azure(ssml):
        spoken.append(ssml.decode("utf-8"))
        return b"ID3fake-mp3"

    monkeypatch.setenv("ELITE_AVATAR_TTS_KEY", "server-key")
    monkeypatch.setenv("ELITE_AVATAR_TTS_REGION", "westeurope")
    c = create_demo_app(tts_provider="azure", tts_transport=fake_azure).test_client()
    conv = _start(c)["conversation_id"]
    c.post("/elite-avatar/api/message", json={"conversation_id": conv, "text": "Hi"}, headers=HEADERS)
    r = c.post("/elite-avatar/api/tts", headers=HEADERS,
               json={"conversation_id": conv, "text": "السعر 500 شيكل مضمون"})
    assert r.status_code == 200 and r.mimetype == "audio/mpeg"
    assert "500" not in spoken[-1] and "Welcome to Elite Insurance" in spoken[-1]
    assert "en-US-JennyNeural" in spoken[-1]


def test_ssml_is_escaped(monkeypatch):
    seen = []
    monkeypatch.setenv("ELITE_AVATAR_TTS_KEY", "k")
    monkeypatch.setenv("ELITE_AVATAR_TTS_REGION", "r")
    create_demo_app(tts_provider="azure", tts_transport=lambda s: seen.append(s) or b"x")
    state.tts.synthesize("a < b & c", "ar")
    assert b"a &lt; b &amp; c" in seen[0] and b"ar-JO-SanaNeural" in seen[0]


def test_provider_failure_returns_502_so_the_browser_falls_back(monkeypatch):
    def broken(ssml):
        raise TTSError("provider down")

    monkeypatch.setenv("ELITE_AVATAR_TTS_KEY", "k")
    monkeypatch.setenv("ELITE_AVATAR_TTS_REGION", "r")
    c = create_demo_app(tts_provider="azure", tts_transport=broken).test_client()
    conv = _start(c)["conversation_id"]
    r = c.post("/elite-avatar/api/tts", json={"conversation_id": conv}, headers=HEADERS)
    assert r.status_code == 502


def test_azure_without_key_stays_off():
    create_demo_app(tts_provider="azure")
    assert state.tts is None


def test_same_text_is_synthesised_once():
    calls = []
    import os
    os.environ["ELITE_AVATAR_TTS_KEY"], os.environ["ELITE_AVATAR_TTS_REGION"] = "k", "r"
    try:
        create_demo_app(tts_provider="azure", tts_transport=lambda s: calls.append(s) or b"x")
        state.tts.synthesize("مرحبا", "ar")
        state.tts.synthesize("مرحبا", "ar")
        assert len(calls) == 1
    finally:
        del os.environ["ELITE_AVATAR_TTS_KEY"], os.environ["ELITE_AVATAR_TTS_REGION"]
