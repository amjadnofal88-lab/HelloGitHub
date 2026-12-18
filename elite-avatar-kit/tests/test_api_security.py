"""Request checks, secrets, and proof that existing app routes are untouched."""

import pathlib
import re

from flask import Flask, abort, render_template_string, request

from conftest import HEADERS
from elite_avatar import elite_avatar_bp, state
from elite_avatar.store import RateLimiter

PKG = pathlib.Path(__file__).resolve().parents[1] / "elite_avatar"


def test_requires_custom_header(client):
    r = client.post("/elite-avatar/api/start", json={})
    assert r.status_code == 400 and r.get_json()["error"] == "missing_header"


def test_rejects_other_origins(client):
    r = client.post("/elite-avatar/api/start", json={},
                    headers={**HEADERS, "Origin": "https://evil.example"})
    assert r.status_code == 403


def test_requires_json(client):
    r = client.post("/elite-avatar/api/start", data="lang=ar", headers=HEADERS)
    assert r.status_code == 415


def test_rejects_long_and_empty_messages(client, chat):
    r = client.post("/elite-avatar/api/message", headers=HEADERS,
                    json={"conversation_id": chat.conversation_id, "text": "ا" * 501})
    assert r.status_code == 400 and r.get_json()["error"] == "message_too_long"
    r = client.post("/elite-avatar/api/message", headers=HEADERS,
                    json={"conversation_id": chat.conversation_id, "text": "   "})
    assert r.status_code == 400


def test_rejects_unknown_actions(client, chat):
    r = client.post("/elite-avatar/api/message", headers=HEADERS,
                    json={"conversation_id": chat.conversation_id, "action": "co:<script>"})
    assert r.status_code == 400


def test_unknown_conversation_is_gone(client):
    r = client.post("/elite-avatar/api/message", headers=HEADERS,
                    json={"conversation_id": "nope", "text": "hi"})
    assert r.status_code == 410


def test_rate_limit(client):
    state.limiter = RateLimiter(limit=3, window_seconds=60)
    codes = [client.post("/elite-avatar/api/start", json={}, headers=HEADERS).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3:] == [429, 429]


def test_api_responses_are_not_cached(client):
    r = client.post("/elite-avatar/api/start", json={}, headers=HEADERS)
    assert r.headers["Cache-Control"] == "no-store"


def test_health_reports_mock_mode(client):
    assert client.get("/elite-avatar/api/health").get_json() == {"ok": True, "mode": "mock", "demo": True,
                                                                 "tts": False}


# ---------------------------------------------------------------- secrets
def test_no_keys_or_secrets_in_browser_files():
    pattern = re.compile(r"(api[_-]?key|x-api-key|sk-[A-Za-z0-9]|ELITE_AVATAR_LLM|anthropic|secret)", re.I)
    for path in list((PKG / "static").glob("*")) + list((PKG / "templates").rglob("*.html")):
        assert not pattern.search(path.read_text(encoding="utf-8")), path.name


def test_server_key_never_reaches_the_page(monkeypatch):
    monkeypatch.setenv("ELITE_AVATAR_MODE", "llm")
    monkeypatch.setenv("ELITE_AVATAR_LLM_API_KEY", "KEY-SENTINEL-123")
    from elite_avatar import create_demo_app
    app = create_demo_app(mode="llm", llm_transport=lambda payload: "مرحبا")
    c = app.test_client()
    pages = [c.get("/elite-avatar/demo").get_data(as_text=True),
             c.get("/elite-avatar/static/avatar.js").get_data(as_text=True),
             c.post("/elite-avatar/api/start", json={}, headers=HEADERS).get_data(as_text=True)]
    assert all("KEY-SENTINEL-123" not in p for p in pages)


def test_bot_text_is_never_inserted_as_html():
    js = (PKG / "static" / "avatar.js").read_text(encoding="utf-8")
    assignments = re.findall(r"\.innerHTML\s*=\s*([^;]+);", js)
    assert assignments == ['"<i></i><i></i><i></i>"']   # constant typing dots only
    assert "el.textContent = text" in js


# ---------------------------------------------------------------- host app untouched
def _host_app():
    """A stand-in for quote-saas with its own quote page and an admin route."""
    app = Flask("host")
    app.config["SECRET_KEY"] = "test"

    @app.get("/quote")
    def quote():
        return render_template_string(
            "<!doctype html><html dir='rtl'><body><h1>quote</h1>"
            "{% include 'elite_avatar/_widget.html' %}</body></html>")

    @app.get("/admin")
    def admin():
        if request.headers.get("X-Admin") != "yes":
            abort(403)
        return "admin ok"

    return app


def test_existing_routes_and_admin_rules_are_unchanged():
    plain = _host_app()                       # quote-saas as it is today
    with_avatar = _host_app()                 # the same app with the avatar installed
    with_avatar.register_blueprint(elite_avatar_bp)

    before = {r.rule for r in plain.url_map.iter_rules()}
    after = {r.rule for r in with_avatar.url_map.iter_rules()}
    added = after - before
    assert added and all(rule.startswith("/elite-avatar/") for rule in added)
    assert before <= after

    def admin_codes(app):
        c = app.test_client()
        return c.get("/admin").status_code, c.get("/admin", headers={"X-Admin": "yes"}).status_code

    assert admin_codes(plain) == admin_codes(with_avatar) == (403, 200)


def test_widget_renders_inside_quote_page_and_demo_page_stays_off():
    host = _host_app()
    host.register_blueprint(elite_avatar_bp)
    c = host.test_client()
    html = c.get("/quote").get_data(as_text=True)
    assert 'id="ea-root"' in html and "/elite-avatar/static/avatar.js" in html
    assert 'data-api="/elite-avatar/api"' in html
    assert c.get("/elite-avatar/demo").status_code == 404   # demo page is opt-in


def test_widget_passes_csrf_token_when_host_uses_flask_wtf():
    host = _host_app()
    host.register_blueprint(elite_avatar_bp)
    host.jinja_env.globals["csrf_token"] = lambda: "TOKEN-XYZ"
    html = host.test_client().get("/quote").get_data(as_text=True)
    assert 'data-csrf="TOKEN-XYZ"' in html
