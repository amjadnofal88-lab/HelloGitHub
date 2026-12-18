"""In-memory conversation store, hand-off queue and rate limiter.

Everything lives in process memory and disappears on restart: the prototype
keeps no customer data on disk. Before production these must move to the
real database (see PRE_LAUNCH_TESTS.md, section "Data and storage").
"""

import secrets
import string
import threading
import time
from collections import deque
from dataclasses import dataclass, field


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
    transcript: list = field(default_factory=list)  # redacted only
    created: float = field(default_factory=time.time)
    updated: float = field(default_factory=time.time)

    def log(self, who, text):
        self.transcript.append({"who": who, "text": text, "at": time.time()})
        del self.transcript[:-60]  # keep the last 60 lines
        self.updated = time.time()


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

    @staticmethod
    def _new_ref():
        alphabet = string.ascii_uppercase + string.digits
        return "DEMO-" + "".join(secrets.choice(alphabet) for _ in range(6))

    def open(self, conv, reason="customer_request"):
        ticket = {
            "ref": self._new_ref(),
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
