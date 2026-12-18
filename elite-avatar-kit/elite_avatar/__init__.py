"""Elite AI avatar (النخبة للتأمين) as a self-contained Flask blueprint.

Install in the existing quote-saas app with two lines (see INTEGRATION.md):

    from elite_avatar import elite_avatar_bp
    app.register_blueprint(elite_avatar_bp)

and one line before </body> in templates/quote.html:

    {% include "elite_avatar/_widget.html" %}

The blueprint adds routes under /elite-avatar/ only. It does not touch
existing routes, sessions, users or admin permissions.
"""

import logging
import os
import re

from flask import Blueprint, abort, current_app, jsonify, render_template, request

from .engine import Engine
from .llm import build_llm
from .store import ConversationStore, HandoffQueue, RateLimiter

__all__ = ["elite_avatar_bp", "create_demo_app"]

log = logging.getLogger("elite_avatar")

MAX_BODY_BYTES = 4096


def _log_new_handoff(ticket):
    log.info("DEMO hand-off opened: %s (service=%s, company=%s, lang=%s)",
             ticket["ref"], ticket["service"], ticket["company"], ticket["lang"])


class _State:
    """Per-process objects. Created lazily so tests can reset them."""

    def __init__(self):
        self.reset()

    def reset(self, llm_transport=None, mode=None):
        self.conversations = ConversationStore()
        self.handoffs = HandoffQueue(on_new=_log_new_handoff)
        self.limiter = RateLimiter(
            limit=int(os.environ.get("ELITE_AVATAR_RATE_LIMIT", "20")),
            window_seconds=60,
        )
        self.llm = build_llm(mode=mode, transport=llm_transport)
        self.engine = Engine(self.handoffs, llm=self.llm)


state = _State()

elite_avatar_bp = Blueprint(
    "elite_avatar",
    __name__,
    url_prefix="/elite-avatar",
    template_folder="templates",
    static_folder="static",
    static_url_path="/static",
)


# ------------------------------------------------------------------ helpers
def _error(code, status):
    return jsonify({"ok": False, "error": code}), status


def _client_key():
    return request.headers.get("X-Forwarded-For", request.remote_addr or "?").split(",")[0].strip() \
        if current_app.config.get("ELITE_AVATAR_TRUST_PROXY") else (request.remote_addr or "?")


def _same_origin():
    origin = request.headers.get("Origin")
    if not origin:
        return True  # same-origin fetch from older browsers may omit it
    return origin.rstrip("/") == request.host_url.rstrip("/")


def _guard_request():
    """Checks shared by every POST endpoint. Returns an error response or None."""
    if request.headers.get("X-Elite-Avatar") != "1":
        return _error("missing_header", 400)
    if not _same_origin():
        return _error("cross_origin", 403)
    if request.content_length and request.content_length > MAX_BODY_BYTES:
        return _error("too_large", 413)
    if not request.is_json:
        return _error("json_required", 415)
    if not state.limiter.allow(_client_key()):
        return _error("rate_limited", 429)
    return None


def _payload():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def _max_input():
    return int(current_app.config.get("ELITE_AVATAR_MAX_INPUT", 500))


_ACTION_RE = re.compile(r"^[a-z_]{2,20}(:[a-z_]{2,20})?$")


@elite_avatar_bp.after_request
def _no_store(resp):
    if request.path.startswith("/elite-avatar/api/"):
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# ------------------------------------------------------------------ API
@elite_avatar_bp.post("/api/start")
def api_start():
    err = _guard_request()
    if err:
        return err
    lang = _payload().get("lang")
    lang = lang if lang in ("ar", "en", "he") else "ar"
    conv = state.conversations.create(lang=lang)
    reply = state.engine.start(conv)
    return jsonify({"ok": True, "conversation_id": conv.id, "reply": reply.to_dict(),
                    "demo": True, "handoff_open": False, "mode": "llm" if state.llm else "mock"})


@elite_avatar_bp.post("/api/message")
def api_message():
    err = _guard_request()
    if err:
        return err
    body = _payload()
    conv = state.conversations.get(body.get("conversation_id"))
    if conv is None:
        return _error("conversation_expired", 410)
    text = body.get("text")
    action = body.get("action")
    lang_hint = body.get("lang")
    if action is not None:
        if not isinstance(action, str) or not _ACTION_RE.match(action):
            return _error("bad_action", 400)
        reply = state.engine.handle(conv, action=action,
                                    lang_hint=lang_hint if lang_hint in ("ar", "en", "he") else None)
    else:
        if not isinstance(text, str) or not text.strip():
            return _error("empty_message", 400)
        if len(text) > _max_input():
            return _error("message_too_long", 400)
        reply = state.engine.handle(conv, text=text)
    return jsonify({"ok": True, "reply": reply.to_dict(), "demo": True,
                    "handoff_open": bool(conv.handoff_ticket)})


@elite_avatar_bp.post("/api/handoff")
def api_handoff():
    err = _guard_request()
    if err:
        return err
    conv = state.conversations.get(_payload().get("conversation_id"))
    if conv is None:
        return _error("conversation_expired", 410)
    reply = state.engine.handle(conv, action="handoff")
    return jsonify({"ok": True, "reply": reply.to_dict(), "demo": True,
                    "handoff_open": bool(conv.handoff_ticket)})


@elite_avatar_bp.get("/api/health")
def api_health():
    return jsonify({"ok": True, "mode": "llm" if state.llm else "mock", "demo": True})


@elite_avatar_bp.get("/demo")
def demo_page():
    if not current_app.config.get("ELITE_AVATAR_ENABLE_DEMO_PAGE"):
        abort(404)
    style = request.args.get("style")
    return render_template("elite_avatar/demo.html",
                           elite_avatar_style=style if style in ("hijab", "classic") else None)


# ------------------------------------------------------------------ demo app
def create_demo_app(mode=None, llm_transport=None):
    """Stand-alone Flask app for trying the avatar without quote-saas."""
    from flask import Flask

    app = Flask(__name__)
    app.config.update(
        ELITE_AVATAR_ENABLE_DEMO_PAGE=True,
        SECRET_KEY=os.environ.get("SECRET_KEY") or os.urandom(32),
    )
    state.reset(llm_transport=llm_transport, mode=mode)
    app.register_blueprint(elite_avatar_bp)

    @app.after_request
    def _security_headers(resp):
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
            "connect-src 'self'; media-src 'self' blob:; frame-ancestors 'none'",
        )
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault("Permissions-Policy", "microphone=(self), camera=()")
        return resp

    @app.get("/")
    def index():
        from flask import redirect
        return redirect("/elite-avatar/demo")

    return app
