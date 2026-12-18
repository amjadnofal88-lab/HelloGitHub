"""Optional server-side voice, for a Levantine/Palestinian-sounding voice.

OFF by default: browsers then use their own voices. When on, /api/tts voices
ONLY the last reply of a conversation (never text sent by the browser), so the
endpoint cannot be used as a free text-to-speech service, and the provider key
stays on the server.

Settings (environment variables):
  ELITE_AVATAR_TTS            "none" (default) | "azure"
  ELITE_AVATAR_TTS_KEY        provider key (server only)
  ELITE_AVATAR_TTS_REGION     Azure region, e.g. "westeurope"
  ELITE_AVATAR_TTS_VOICE_AR   default "ar-JO-SanaNeural" (Levantine; no Palestinian voice is assumed)
  ELITE_AVATAR_TTS_VOICE_EN   default "en-US-JennyNeural"
  ELITE_AVATAR_TTS_VOICE_HE   default "he-IL-HilaNeural"
Voice names must be checked against the provider's current list before launch.
"""

import hashlib
import io
import logging
import math
import os
import struct
import threading
import urllib.error
import urllib.request
import wave
from collections import OrderedDict
from xml.sax.saxutils import escape

log = logging.getLogger("elite_avatar.tts")

LOCALES = {"ar": "ar-JO", "en": "en-US", "he": "he-IL"}
DEFAULT_VOICES = {"ar": "ar-JO-SanaNeural", "en": "en-US-JennyNeural", "he": "he-IL-HilaNeural"}


class TTSError(Exception):
    pass


class AzureTTS:
    name = "azure"

    def __init__(self, key, region, transport=None):
        self.key, self.region, self.transport = key, region, transport
        self.voices = {lang: os.environ.get("ELITE_AVATAR_TTS_VOICE_" + lang.upper(), v)
                       for lang, v in DEFAULT_VOICES.items()}

    def synthesize(self, text, lang):
        locale = LOCALES.get(lang, "ar-JO")
        voice = self.voices.get(lang, self.voices["ar"])
        ssml = (f"<speak version='1.0' xml:lang='{locale}'><voice name='{escape(voice)}'>"
                f"{escape(text)}</voice></speak>").encode("utf-8")
        if self.transport:
            return self.transport(ssml), "audio/mpeg"
        req = urllib.request.Request(
            f"https://{self.region}.tts.speech.microsoft.com/cognitiveservices/v1",
            data=ssml, method="POST",
            headers={"Ocp-Apim-Subscription-Key": self.key,
                     "Content-Type": "application/ssml+xml",
                     "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
                     "User-Agent": "elite-avatar"},
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.read(), "audio/mpeg"
        except (urllib.error.URLError, TimeoutError) as exc:
            raise TTSError(str(exc)) from exc


class ToneTTS:
    """Test provider: a WAV whose loudness rises and falls like syllables."""

    name = "tone"

    def synthesize(self, text, lang):
        rate = 16000
        seconds = min(6.0, max(0.8, len(text) * 0.05))
        frames = io.BytesIO()
        with wave.open(frames, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            samples = bytearray()
            for i in range(int(rate * seconds)):
                t = i / rate
                envelope = max(0.0, math.sin(2 * math.pi * 4 * t)) ** 2
                samples += struct.pack("<h", int(12000 * envelope * math.sin(2 * math.pi * 220 * t)))
            w.writeframes(bytes(samples))
        return frames.getvalue(), "audio/wav"


class CachedTTS:
    def __init__(self, provider, size=64):
        self.provider = provider
        self.size = size
        self._cache = OrderedDict()
        self._lock = threading.Lock()

    @property
    def name(self):
        return self.provider.name

    def synthesize(self, text, lang):
        key = hashlib.sha256(f"{lang}|{text}".encode("utf-8")).hexdigest()
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        result = self.provider.synthesize(text, lang)
        with self._lock:
            self._cache[key] = result
            while len(self._cache) > self.size:
                self._cache.popitem(last=False)
        return result


def build_tts(provider=None, transport=None):
    provider = (provider or os.environ.get("ELITE_AVATAR_TTS", "none")).lower()
    if provider == "azure":
        key = os.environ.get("ELITE_AVATAR_TTS_KEY", "")
        region = os.environ.get("ELITE_AVATAR_TTS_REGION", "")
        if not (key and region) and transport is None:
            log.warning("ELITE_AVATAR_TTS=azure but key or region is missing; using browser voices")
            return None
        return CachedTTS(AzureTTS(key, region, transport=transport))
    if provider == "tone":
        return CachedTTS(ToneTTS())
    return None
