"""Conversation store, hand-off queue and rate limiter.

Two back-ends with the same methods:
  * memory (default): nothing is written to disk; one worker only.
  * SQLite (set ELITE_AVATAR_DB=/path/elite_avatar.sqlite3): shared by all
    workers of the app, survives restarts. Only redacted text is stored.
Conversations expire after ELITE_AVATAR_TTL seconds of silence (default 1800);
hand-off tickets are kept ELITE_AVATAR_HANDOFF_DAYS days (default 30).
"""

import json
import os
import secrets
import sqlite3
import string
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass, field, fields


@dataclass
class Conversation:
    id: str
    lang: str = "ar"
    service: str = None
    company: str = None
    awaiting: str = None  # "preference" | "confirm_recommend" | None
    recommended: str = None
    fallbacks: int = 0
    handoff_ticket: str = None
    last_speak: str = ""   # last reply text, the only text /api/tts will voice
    last_lang: str = "ar"
    transcript: list = field(default_factory=list)  # redacted only
    created: float = field(default_factory=time.time)
    updated: float = field(default_factory=time.time)

    def log(self, who, text):
        self.transcript.append({"who": who, "text": text, "at": time.time()})
        del self.transcript[:-60]  # keep the last 60 lines
        self.updated = time.time()

    def to_json(self):
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, raw):
        data = json.loads(raw)
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})


def _new_ref():
    alphabet = string.ascii_uppercase + string.digits
    return "DEMO-" + "".join(secrets.choice(alphabet) for _ in range(6))


def _new_ticket(conv, reason):
    return {
        "ref": _new_ref(),
        "conversation_id": conv.id,
        "lang": conv.lang,
        "service": conv.service,
        "company": conv.company,
        "reason": reason,
        "transcript": list(conv.transcript),  # already redacted
        "messages_after_handoff": [],
        "status": "waiting_demo_agent",
        "created": time.time(),
        "demo": True,
    }


class ConversationStore:
    def __init__(self, ttl_seconds=1800, max_items=2000):
        self.ttl = ttl_seconds
        self.max_items = max_items
        self._items = {}
        self._lock = threading.Lock()

    def create(self, lang="ar"):
        conv = Conversation(id=secrets.token_urlsafe(18), lang=lang)
        with self._lock:
            self._evict()
            self._items[conv.id] = conv
        return conv

    def get(self, conv_id):
        if not conv_id or not isinstance(conv_id, str) or len(conv_id) > 64:
            return None
        with self._lock:
            conv = self._items.get(conv_id)
            if conv and time.time() - conv.updated > self.ttl:
                del self._items[conv_id]
                return None
            return conv

    def save(self, conv):
        """Objects are shared by reference in memory; kept for a common API."""
        conv.updated = time.time()

    def _evict(self):
        now = time.time()
        for key in [k for k, c in self._items.items() if now - c.updated > self.ttl]:
            del self._items[key]
        while len(self._items) >= self.max_items:
            oldest = min(self._items.values(), key=lambda c: c.updated)
            del self._items[oldest.id]

    def __len__(self):
        return len(self._items)


class HandoffQueue:
    """Demo hand-off: creates a reference and keeps it in memory only.

    In production this is where a ticket is opened in the office system and a
    staff member is notified. Nothing here contacts anyone.
    """

    def __init__(self, max_items=500, on_new=None):
        self._items = deque(maxlen=max_items)
        self._lock = threading.Lock()
        self.on_new = on_new

    def open(self, conv, reason="customer_request"):
        ticket = _new_ticket(conv, reason)
        with self._lock:
            self._items.append(ticket)
        if self.on_new:
            self.on_new(ticket)
        return ticket

    def add_message(self, ref, text):
        with self._lock:
            for ticket in self._items:
                if ticket["ref"] == ref:
                    ticket["messages_after_handoff"].append(text)
                    return True
        return False

    def get(self, ref):
        with self._lock:
            for ticket in self._items:
                if ticket["ref"] == ref:
                    return ticket
        return None

    def __len__(self):
        return len(self._items)


class RateLimiter:
    """Sliding-window limit per client key (IP address by default)."""

    def __init__(self, limit=20, window_seconds=60):
        self.limit = limit
        self.window = window_seconds
        self._hits = {}
        self._lock = threading.Lock()

    def allow(self, key):
        now = time.time()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            if len(self._hits) > 10000:
                self._hits = {k: v for k, v in self._hits.items() if v and now - v[-1] <= self.window}
            return True


# ---------------------------------------------------------------- SQLite
class _Sqlite:
    """One short-lived connection per call: safe across threads and workers."""

    def __init__(self, path):
        self.path = path
        folder = os.path.dirname(os.path.abspath(path))
        os.makedirs(folder, exist_ok=True)
        with self._conn() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS ea_conversations ("
                       "id TEXT PRIMARY KEY, data TEXT NOT NULL, updated REAL NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS ea_handoffs ("
                       "ref TEXT PRIMARY KEY, data TEXT NOT NULL, created REAL NOT NULL)")
            db.execute("CREATE INDEX IF NOT EXISTS ea_conv_updated ON ea_conversations(updated)")
            db.execute("CREATE INDEX IF NOT EXISTS ea_handoff_created ON ea_handoffs(created)")

    def _conn(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.execute("PRAGMA busy_timeout=10000")
        return _Closing(db)


class _Closing:
    """sqlite3 connection as a context manager that also closes it."""

    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self.db

    def __exit__(self, *exc):
        self.db.close()
        return False


class SqliteConversationStore(_Sqlite):
    def __init__(self, path, ttl_seconds=1800):
        super().__init__(path)
        self.ttl = ttl_seconds

    def create(self, lang="ar"):
        conv = Conversation(id=secrets.token_urlsafe(18), lang=lang)
        with self._conn() as db:
            db.execute("DELETE FROM ea_conversations WHERE updated < ?", (time.time() - self.ttl,))
            db.execute("INSERT INTO ea_conversations (id, data, updated) VALUES (?, ?, ?)",
                       (conv.id, conv.to_json(), conv.updated))
        return conv

    def get(self, conv_id):
        if not conv_id or not isinstance(conv_id, str) or len(conv_id) > 64:
            return None
        with self._conn() as db:
            row = db.execute("SELECT data, updated FROM ea_conversations WHERE id = ?",
                             (conv_id,)).fetchone()
            if not row:
                return None
            if time.time() - row[1] > self.ttl:
                db.execute("DELETE FROM ea_conversations WHERE id = ?", (conv_id,))
                return None
        return Conversation.from_json(row[0])

    def save(self, conv):
        conv.updated = time.time()
        with self._conn() as db:
            db.execute("INSERT INTO ea_conversations (id, data, updated) VALUES (?, ?, ?) "
                       "ON CONFLICT(id) DO UPDATE SET data = excluded.data, updated = excluded.updated",
                       (conv.id, conv.to_json(), conv.updated))

    def __len__(self):
        with self._conn() as db:
            return db.execute("SELECT COUNT(*) FROM ea_conversations WHERE updated >= ?",
                              (time.time() - self.ttl,)).fetchone()[0]


class SqliteHandoffQueue(_Sqlite):
    def __init__(self, path, retention_days=30, on_new=None):
        super().__init__(path)
        self.retention = retention_days * 86400
        self.on_new = on_new

    def open(self, conv, reason="customer_request"):
        ticket = _new_ticket(conv, reason)
        with self._conn() as db:
            db.execute("DELETE FROM ea_handoffs WHERE created < ?", (time.time() - self.retention,))
            db.execute("INSERT INTO ea_handoffs (ref, data, created) VALUES (?, ?, ?)",
                       (ticket["ref"], json.dumps(ticket, ensure_ascii=False), ticket["created"]))
        if self.on_new:
            self.on_new(ticket)
        return ticket

    def add_message(self, ref, text):
        with self._conn() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT data FROM ea_handoffs WHERE ref = ?", (ref,)).fetchone()
            if not row:
                db.execute("ROLLBACK")
                return False
            ticket = json.loads(row[0])
            ticket["messages_after_handoff"].append(text)
            db.execute("UPDATE ea_handoffs SET data = ? WHERE ref = ?",
                       (json.dumps(ticket, ensure_ascii=False), ref))
            db.execute("COMMIT")
        return True

    def get(self, ref):
        with self._conn() as db:
            row = db.execute("SELECT data FROM ea_handoffs WHERE ref = ?", (ref,)).fetchone()
        return json.loads(row[0]) if row else None

    def __len__(self):
        with self._conn() as db:
            return db.execute("SELECT COUNT(*) FROM ea_handoffs").fetchone()[0]


def build_stores(on_new=None, db_path=None):
    """Pick the back-end from ELITE_AVATAR_DB (empty = memory)."""
    db_path = db_path if db_path is not None else os.environ.get("ELITE_AVATAR_DB", "")
    ttl = int(os.environ.get("ELITE_AVATAR_TTL", "1800"))
    if db_path:
        days = int(os.environ.get("ELITE_AVATAR_HANDOFF_DAYS", "30"))
        return (SqliteConversationStore(db_path, ttl_seconds=ttl),
                SqliteHandoffQueue(db_path, retention_days=days, on_new=on_new))
    return ConversationStore(ttl_seconds=ttl), HandoffQueue(on_new=on_new)
