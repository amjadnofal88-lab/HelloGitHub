"""Browser tests: mouth moves while speaking, voice input works, text mode works.

Speech is faked in the page (headless browsers have no voices or microphone),
so these tests check the widget's behaviour, not the quality of a real voice.
Skipped automatically when Playwright or Chrome is not installed.
"""

import os
import threading

import pytest

pw = pytest.importorskip("playwright.sync_api")

from werkzeug.serving import make_server  # noqa: E402

from elite_avatar import create_demo_app  # noqa: E402

FAKE_SPEECH = r"""
(() => {
  const voices = [{lang:'ar-PS',name:'Fake AR'},{lang:'en-US',name:'Fake EN'},{lang:'he-IL',name:'Fake HE'}];
  window.__spoken = [];
  const synth = {
    speaking:false, pending:false, onvoiceschanged:null,
    getVoices(){ return voices; },
    speak(u){ this.speaking = true; window.__spoken.push(u.text);
      setTimeout(() => { u.onstart && u.onstart({});
        let i = 0; const iv = setInterval(() => { i += 4;
          u.onboundary && u.onboundary({charIndex:i});
          if (i >= u.text.length) { clearInterval(iv); this.speaking = false; u.onend && u.onend({}); }
        }, 30); }, 10); },
    cancel(){ this.speaking = false; }
  };
  Object.defineProperty(window, 'speechSynthesis', {value: synth, configurable: true});
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  window.SpeechRecognition = function () {
    const self = this;
    this.start = () => setTimeout(() => {
      self.onstart && self.onstart();
      const r = [{0:{transcript: window.__heard || 'بدي تأمين شامل'}, isFinal:true, length:1}];
      self.onresult && self.onresult({resultIndex:0, results:r});
      self.onend && self.onend();
    }, 20);
    this.stop = () => {}; this.abort = () => {};
  };
})();
"""


@pytest.fixture(scope="module")
def server():
    app = create_demo_app()
    srv = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        exe = os.environ.get("CHROME_PATH", "/usr/bin/google-chrome")
        try:
            b = p.chromium.launch(executable_path=exe if os.path.exists(exe) else None, args=["--no-sandbox"])
        except Exception as exc:  # no browser available
            pytest.skip(f"no browser: {exc}")
        yield b
        b.close()


@pytest.fixture()
def page(browser, server):
    ctx = browser.new_context(viewport={"width": 1280, "height": 860}, bypass_csp=True)
    ctx.add_init_script(FAKE_SPEECH)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(server + "/elite-avatar/demo")
    yield pg
    assert errors == []
    ctx.close()


BOT = "document.querySelectorAll('.ea-msg-bot:not(.ea-typing), .ea-msg-system').length"


def test_opens_greets_and_speaks_with_moving_mouth(page):
    page.click(".ea-launcher")
    page.wait_for_function(f"{BOT} >= 1")
    page.wait_for_function("document.getElementById('ea-root').classList.contains('ea-speaking')")
    samples = page.evaluate("""() => new Promise(res => { const out = []; let n = 0;
        const iv = setInterval(() => { out.push(parseFloat(getComputedStyle(document.getElementById('ea-root'))
          .getPropertyValue('--ea-mouth')) || 0); if (++n >= 30) { clearInterval(iv); res(out); } }, 40); })""")
    assert max(samples) > 0.4, samples           # opens while speaking
    assert len({round(s, 2) for s in samples}) > 5  # and keeps moving
    page.wait_for_function("!document.getElementById('ea-root').classList.contains('ea-speaking')", timeout=20000)
    page.wait_for_function("(parseFloat(getComputedStyle(document.getElementById('ea-root')).getPropertyValue('--ea-mouth'))||0) === 0")
    spoken = page.evaluate("window.__spoken.join(' ')")
    assert "نور" in spoken and "👋" not in spoken   # emoji are not read aloud


def test_voice_input_sends_message(page):
    page.click(".ea-launcher")
    page.wait_for_function(f"{BOT} >= 1")
    page.click(".ea-mic")
    page.wait_for_function(f"{BOT} >= 2")
    assert "بدي تأمين شامل" in page.inner_text(".ea-msg-user")
    assert "الشامل" in page.locator(".ea-msg-bot").last.inner_text()


def test_text_mode_with_voice_off(page):
    page.click(".ea-launcher")
    page.wait_for_function(f"{BOT} >= 1")
    page.click(".ea-voice-toggle")
    assert page.get_attribute(".ea-voice-toggle", "aria-pressed") == "false"
    before = page.evaluate("window.__spoken.length")
    page.fill(".ea-input", "How much is comprehensive insurance?")
    page.press(".ea-input", "Enter")
    page.wait_for_function(f"{BOT} >= 2")
    assert page.evaluate("window.__spoken.length") == before        # nothing spoken
    assert page.get_attribute(".ea-panel", "dir") == "ltr"          # switched to English
    assert "don't give prices" in page.locator(".ea-msg-bot").last.inner_text()


def test_handoff_button_and_hebrew(page):
    page.click(".ea-launcher")
    page.wait_for_function(f"{BOT} >= 1")
    page.click(".ea-langs button[data-lang='he']")
    page.wait_for_function(f"{BOT} >= 2")
    assert page.get_attribute(".ea-panel", "dir") == "rtl"
    page.click(".ea-human")
    page.wait_for_function("document.querySelectorAll('.ea-msg-system').length >= 1")
    assert "DEMO-" in page.inner_text(".ea-msg-system")
    assert page.evaluate("document.getElementById('ea-root').classList.contains('ea-handoff')")


def test_bot_text_cannot_inject_html(page):
    page.click(".ea-launcher")
    page.wait_for_function(f"{BOT} >= 1")
    page.fill(".ea-input", "<img src=x onerror=alert(1)>")
    page.press(".ea-input", "Enter")
    page.wait_for_function(f"{BOT} >= 2")
    assert page.locator(".ea-log img").count() == 0
