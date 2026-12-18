"""Browser test for the server voice: the mouth follows the audio itself.

Uses the built-in test tone as the "voice". Skipped without Playwright/Chrome.
"""

import os
import threading

import pytest

pw = pytest.importorskip("playwright.sync_api")

from werkzeug.serving import make_server  # noqa: E402

from elite_avatar import create_demo_app  # noqa: E402

COUNT_BROWSER_VOICE = r"""
(() => {
  window.__browserSpoke = 0;
  const synth = { speaking:false, pending:false, onvoiceschanged:null,
    getVoices(){ return [{lang:'ar-PS',name:'Fake AR'}]; },
    speak(u){ window.__browserSpoke++; }, cancel(){} };
  Object.defineProperty(window, 'speechSynthesis', {value: synth, configurable: true});
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
})();
"""


@pytest.fixture(scope="module")
def server():
    app = create_demo_app(tts_provider="tone")
    srv = make_server("127.0.0.1", 0, app)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        exe = os.environ.get("CHROME_PATH", "/usr/bin/google-chrome")
        try:
            b = p.chromium.launch(executable_path=exe if os.path.exists(exe) else None,
                                  args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        except Exception as exc:
            pytest.skip(f"no browser: {exc}")
        yield b
        b.close()


def test_mouth_follows_server_audio(browser, server):
    ctx = browser.new_context(bypass_csp=True)
    ctx.add_init_script(COUNT_BROWSER_VOICE)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(server + "/elite-avatar/demo")
    page.click(".ea-launcher")
    page.wait_for_function("document.getElementById('ea-root').classList.contains('ea-speaking')", timeout=15000)
    samples = page.evaluate("""() => new Promise(res => { const out = []; let n = 0;
        const iv = setInterval(() => { out.push(parseFloat(getComputedStyle(document.getElementById('ea-root'))
          .getPropertyValue('--ea-mouth')) || 0); if (++n >= 40) { clearInterval(iv); res(out); } }, 30); })""")
    assert max(samples) > 0.3, samples
    assert min(samples) < 0.15, samples            # opens and closes with the syllables
    page.wait_for_function("!document.getElementById('ea-root').classList.contains('ea-speaking')", timeout=20000)
    assert page.evaluate("window.__browserSpoke") == 0   # the browser voice was not used
    assert errors == []
    ctx.close()
