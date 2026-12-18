/* Elite AI avatar — client (النخبة للتأمين)
 * - Talks only to this site's /elite-avatar/api/* endpoints. No API keys here.
 * - Voice in:  Web Speech API (SpeechRecognition), push-to-talk only.
 * - Voice out: the server's voice (/api/tts) when it is switched on, with the
 *   mouth driven by the audio's loudness; otherwise the browser's own voices,
 *   with the mouth driven by the text being spoken.
 * - Text mode always works; voice is an extra.
 */
(function () {
  "use strict";

  var root = document.getElementById("ea-root");
  if (!root || root.dataset.eaReady) return;
  root.dataset.eaReady = "1";

  // ------------------------------------------------------------------ UI text
  var UI = {
    ar: {
      launcher: "اسأل نور", title: "نور", role: "مساعدة ذكاء اصطناعي",
      ready: "جاهزة تساعدك", thinking: "عم بفكّر…", speaking: "عم بحكي…", listening: "عم بسمعك…",
      handoff: "محوّلة لموظف (تجريبي)",
      disclosure: "أنا مساعدة ذكاء اصطناعي، مش موظفة. نسخة تجريبية ببيانات وهمية: ما في بوالص ولا دفع.",
      placeholder: "اكتب سؤالك هون…", send: "إرسال", mic: "احكي بالصوت", micStop: "وقّف التسجيل",
      voiceOn: "الصوت شغّال", voiceOff: "الصوت مطفي", close: "سكّر", human: "👤 حوّلني لموظف",
      demoFooter: "النخبة للتأمين · نسخة تجريبية",
      noMic: "المتصفح ما بيدعم الحكي بالصوت، فيك تكتب سؤالك.",
      micDenied: "ما في إذن للمايكروفون. فيك تكتب بدل الصوت.",
      micNotice: "ملاحظة: تحويل الصوت لنص بيتم عن طريق خدمة المتصفح.",
      noVoice: "ما في صوت لهاي اللغة على جهازك، رح أكمل كتابة.",
      error: "صار خطأ بالاتصال، جرّب كمان مرة.", busy: "رسائل كتير بسرعة، استنى دقيقة وجرّب.",
      expired: "انتهت الجلسة، عم ببلّش من جديد…", tooLong: "الرسالة طويلة، اختصرها لو سمحت."
    },
    en: {
      launcher: "Ask Noor", title: "Noor", role: "AI assistant",
      ready: "Ready to help", thinking: "Thinking…", speaking: "Speaking…", listening: "Listening…",
      handoff: "Passed to an agent (demo)",
      disclosure: "I'm an AI assistant, not an employee. Demo with fake data: no policies, no payments.",
      placeholder: "Type your question…", send: "Send", mic: "Speak", micStop: "Stop recording",
      voiceOn: "Voice on", voiceOff: "Voice off", close: "Close", human: "👤 Talk to a human",
      demoFooter: "Elite Insurance · demo",
      noMic: "This browser doesn't support voice input; please type.",
      micDenied: "Microphone permission was denied. You can type instead.",
      micNotice: "Note: speech-to-text is handled by the browser's speech service.",
      noVoice: "No voice for this language on your device; I'll continue in text.",
      error: "Connection error, please try again.", busy: "Too many messages; please wait a minute.",
      expired: "Session expired, starting again…", tooLong: "That message is too long; please shorten it."
    },
    he: {
      launcher: "שאלו את נור", title: "נור", role: "עוזרת בינה מלאכותית",
      ready: "מוכנה לעזור", thinking: "חושבת…", speaking: "מדברת…", listening: "מקשיבה…",
      handoff: "הועבר לנציג (הדגמה)",
      disclosure: "אני עוזרת בינה מלאכותית, לא עובדת. הדגמה עם נתונים פיקטיביים: אין פוליסות ואין תשלומים.",
      placeholder: "כתבו את השאלה…", send: "שליחה", mic: "דיבור", micStop: "עצירת הקלטה",
      voiceOn: "קול פעיל", voiceOff: "קול כבוי", close: "סגירה", human: "👤 מעבר לנציג",
      demoFooter: "עלית ביטוח · הדגמה",
      noMic: "הדפדפן לא תומך בקלט קולי; אפשר להקליד.",
      micDenied: "אין הרשאה למיקרופון. אפשר להקליד במקום.",
      micNotice: "לתשומת לב: המרת דיבור לטקסט מתבצעת בשירות הדיבור של הדפדפן.",
      noVoice: "אין קול לשפה הזו במכשיר; אמשיך בטקסט.",
      error: "שגיאת חיבור, נסו שוב.", busy: "יותר מדי הודעות; נא להמתין דקה.",
      expired: "פג תוקף השיחה, מתחילים מחדש…", tooLong: "ההודעה ארוכה מדי; נא לקצר."
    }
  };
  var STT_LANG = { ar: "ar-PS", en: "en-US", he: "he-IL" };
  var TTS_PREF = { ar: ["ar-PS", "ar-JO", "ar-SA", "ar-AE", "ar-EG", "ar"], en: ["en-US", "en-GB", "en"], he: ["he-IL", "iw-IL", "he", "iw"] };

  // ------------------------------------------------------------------ elements
  var $ = function (sel) { return root.querySelector(sel); };
  var panel = $(".ea-panel"), launcher = $(".ea-launcher"), log = $(".ea-log"), chipsBox = $(".ea-chips");
  var form = $(".ea-composer"), input = $(".ea-input"), micBtn = $(".ea-mic"), voiceBtn = $(".ea-voice-toggle");
  var statusEl = $(".ea-status"), humanBtn = $(".ea-human"), closeBtn = $(".ea-close");
  var api = root.dataset.api || "/elite-avatar/api";
  var csrf = root.dataset.csrf || (document.querySelector('meta[name="csrf-token"]') || {}).content || "";

  var state = {
    lang: UI[root.dataset.lang] ? root.dataset.lang : "ar",
    conversationId: null, busy: false, handoff: false, statusKey: "ready",
    voice: loadPref("ea-voice", "1") === "1" && "speechSynthesis" in window,
    micNoticeShown: false, noVoiceShown: {}, serverTTS: false
  };

  function loadPref(key, dflt) { try { var v = localStorage.getItem(key); return v === null ? dflt : v; } catch (e) { return dflt; } }
  function savePref(key, val) { try { localStorage.setItem(key, val); } catch (e) { /* storage may be blocked */ } }

  // ------------------------------------------------------------------ i18n
  function applyLang(lang) {
    if (!UI[lang]) return;
    state.lang = lang;
    var ui = UI[lang];
    panel.setAttribute("dir", lang === "en" ? "ltr" : "rtl");
    panel.setAttribute("lang", lang);
    root.querySelectorAll("[data-ui]").forEach(function (el) {
      var key = el.getAttribute("data-ui");
      if (el === statusEl) return;
      if (ui[key]) el.textContent = ui[key];
    });
    root.querySelectorAll("[data-ui-title]").forEach(function (el) {
      var key = el.getAttribute("data-ui-title");
      if (el === micBtn && micBtn.disabled) key = "noMic";
      if (el === voiceBtn) key = state.voice ? "voiceOn" : "voiceOff";
      el.title = ui[key]; el.setAttribute("aria-label", ui[key]);
    });
    input.placeholder = ui.placeholder; input.setAttribute("aria-label", ui.placeholder);
    root.querySelectorAll(".ea-langs button").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.lang === lang));
    });
    setStatus(state.statusKey);
  }

  function setStatus(key) {
    state.statusKey = key;
    statusEl.textContent = UI[state.lang][state.handoff && key === "ready" ? "handoff" : key];
  }

  // ------------------------------------------------------------------ messages
  function addMsg(kind, text, dir) {
    var el = document.createElement("div");
    el.className = "ea-msg ea-msg-" + kind;
    el.textContent = text;                       // never innerHTML: no injected markup
    el.setAttribute("dir", dir || "auto");
    log.appendChild(el);
    log.scrollTop = log.scrollHeight;
    return el;
  }
  function addNote(text) { return addMsg("note", text); }

  var typingEl = null;
  function showTyping(on) {
    if (on && !typingEl) {
      typingEl = document.createElement("div");
      typingEl.className = "ea-msg ea-msg-bot ea-typing";
      typingEl.setAttribute("aria-label", UI[state.lang].thinking);
      typingEl.innerHTML = "<i></i><i></i><i></i>";
      log.appendChild(typingEl); log.scrollTop = log.scrollHeight;
    } else if (!on && typingEl) { typingEl.remove(); typingEl = null; }
  }

  function renderChips(chips) {
    chipsBox.textContent = "";
    (chips || []).forEach(function (c) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "ea-chip"; b.dataset.id = c.id; b.textContent = c.label;
      b.addEventListener("click", function () { sendAction(c.id, c.label); });
      chipsBox.appendChild(b);
    });
  }

  // ------------------------------------------------------------------ network
  function reqHeaders() {
    var headers = { "Content-Type": "application/json", "X-Elite-Avatar": "1" };
    if (csrf) { headers["X-CSRFToken"] = csrf; headers["X-CSRF-Token"] = csrf; }
    return headers;
  }

  function post(path, body) {
    return fetch(api + path, {
      method: "POST", credentials: "same-origin", headers: reqHeaders(), body: JSON.stringify(body)
    }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (j) { j.status = res.status; return j; });
    });
  }

  function handleReply(reply, handoffOpen) {
    if (!reply) return;
    state.handoff = !!handoffOpen;
    root.classList.toggle("ea-handoff", state.handoff);
    if (reply.lang && reply.lang !== state.lang) applyLang(reply.lang);
    var isHandoff = (reply.flags || []).indexOf("handoff") >= 0;
    addMsg(isHandoff ? "system" : "bot", reply.text, reply.dir);
    renderChips(reply.chips);
    setStatus("ready");
    speak(reply.speak || reply.text, reply.lang || state.lang);
  }

  function handleError(res) {
    var ui = UI[state.lang];
    if (res && res.status === 410) { addNote(ui.expired); start(); return; }
    if (res && res.status === 429) { addNote(ui.busy); return; }
    if (res && res.error === "message_too_long") { addNote(ui.tooLong); return; }
    addNote(ui.error);
  }

  function start() {
    state.conversationId = null; state.handoff = false; root.classList.remove("ea-handoff");
    setBusy(true);
    return post("/start", { lang: state.lang }).then(function (j) {
      setBusy(false);
      if (!j.ok) return handleError(j);
      state.conversationId = j.conversation_id;
      state.serverTTS = !!j.tts;
      if (state.serverTTS && voiceBtn.disabled) {
        voiceBtn.disabled = false; state.voice = loadPref("ea-voice", "1") === "1";
        voiceBtn.setAttribute("aria-pressed", String(state.voice)); applyLang(state.lang);
      }
      handleReply(j.reply, j.handoff_open);
    }).catch(function () { setBusy(false); handleError(); });
  }

  function setBusy(on) {
    state.busy = on; showTyping(on);
    if (on) setStatus("thinking");
  }

  function sendText(text) {
    text = (text || "").trim();
    if (!text || state.busy) return;
    ensureAudio();
    if (!state.conversationId) { start().then(function () { sendText(text); }); return; }
    stopSpeaking();
    addMsg("user", text, "auto");
    input.value = "";
    setBusy(true);
    post("/message", { conversation_id: state.conversationId, text: text }).then(function (j) {
      setBusy(false);
      if (!j.ok) return handleError(j);
      handleReply(j.reply, j.handoff_open);
    }).catch(function () { setBusy(false); handleError(); });
  }

  function sendAction(action, label) {
    if (state.busy || !state.conversationId) return;
    ensureAudio();
    stopSpeaking();
    if (label) addMsg("user", label, "auto");
    setBusy(true);
    var body = { conversation_id: state.conversationId, action: action };
    post(action === "handoff" ? "/handoff" : "/message", body).then(function (j) {
      setBusy(false);
      if (!j.ok) return handleError(j);
      handleReply(j.reply, j.handoff_open);
    }).catch(function () { setBusy(false); handleError(); });
  }

  // ------------------------------------------------------------------ mouth / lip-sync
  // Server voice: the mouth follows the audio's loudness (Web Audio analyser).
  // Browser voice: its audio is not exposed, so the mouth follows the text being
  // spoken: vowels open it, lip consonants close it, word boundaries resync it.
  var OPEN = /[aeiouyاآأإوىيئةeאהויע]/i, CLOSED = /[bmpfvبمفפבמ]/i, PAUSE = /[\s.,،؛;:!?؟\-–—()«»"']/;
  var lip = { raf: 0, t0: 0, cps: 13, plan: [], cur: 0, on: false, analyser: null, buf: null };

  function planFor(text) {
    var out = [];
    for (var i = 0; i < text.length; i++) {
      var ch = text[i], v;
      if (PAUSE.test(ch)) v = 0.05;
      else if (CLOSED.test(ch)) v = 0.12;
      else if (OPEN.test(ch)) v = 0.95;
      else v = 0.45 + 0.25 * Math.abs(Math.sin(i * 1.7));
      out.push(v);
    }
    return out;
  }
  function lipStart(text, rate, lang) {
    lip.analyser = null;
    lip.plan = planFor(text);
    lip.cps = (lang === "en" ? 14.5 : 12.5) * (rate || 1);
    lip.t0 = performance.now(); lip.on = true;
    if (!lip.raf) lip.raf = requestAnimationFrame(lipTick);
  }
  function lipSync(charIndex) { if (lip.on) lip.t0 = performance.now() - (charIndex / lip.cps) * 1000; }
  function lipStop() { lip.on = false; }
  function lipTick(now) {
    var target = 0;
    if (lip.on && lip.analyser) {
      lip.analyser.getByteTimeDomainData(lip.buf);
      var sum = 0;
      for (var k = 0; k < lip.buf.length; k++) { var d = (lip.buf[k] - 128) / 128; sum += d * d; }
      var rms = Math.sqrt(sum / lip.buf.length);
      target = rms < 0.02 ? 0 : Math.min(1, rms * 4.5);
    } else if (lip.on) {
      var idx = Math.floor(((now - lip.t0) / 1000) * lip.cps);
      target = idx < lip.plan.length ? lip.plan[idx] : 0;
      target *= 0.85 + Math.random() * 0.3;
    }
    lip.cur += (target - lip.cur) * (target > lip.cur ? 0.55 : 0.35);
    if (lip.cur < 0.01 && !lip.on) {
      lip.cur = 0; root.style.setProperty("--ea-mouth", "0"); lip.raf = 0; return;
    }
    root.style.setProperty("--ea-mouth", Math.min(1, lip.cur).toFixed(3));
    lip.raf = requestAnimationFrame(lipTick);
  }

  // ------------------------------------------------------------------ text-to-speech
  var synth = window.speechSynthesis || null;
  var voices = [];
  function loadVoices() { if (synth) voices = synth.getVoices() || []; }
  if (synth) { loadVoices(); if ("onvoiceschanged" in synth) synth.onvoiceschanged = loadVoices; }

  function pickVoice(lang) {
    var prefs = TTS_PREF[lang] || [lang];
    for (var i = 0; i < prefs.length; i++) {
      var p = prefs[i].toLowerCase();
      for (var j = 0; j < voices.length; j++) {
        var vl = (voices[j].lang || "").toLowerCase().replace("_", "-");
        if (vl === p || (p.length === 2 && vl.indexOf(p + "-") === 0)) return voices[j];
      }
    }
    return null;
  }

  function chunks(text) {
    var parts = text.match(/[^.!?؟。\n]+[.!?؟。]*\s*/g) || [text], out = [], buf = "";
    parts.forEach(function (p) {
      if ((buf + p).length > 180 && buf) { out.push(buf.trim()); buf = ""; }
      buf += p;
    });
    if (buf.trim()) out.push(buf.trim());
    return out;
  }

  var speakToken = 0, safetyTimer = 0;
  function speak(text, lang) {
    if (!state.voice || !text) return;
    if (state.serverTTS) speakServer(text, lang);
    else speakBrowser(text, lang);
  }

  // ---- server voice
  var audioCtx = null, audioEl = null, audioUrl = null;
  function ensureAudio() {
    // Called from a click or key press: browsers only allow audio after one.
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try {
      if (!audioCtx) audioCtx = new AC();
      if (audioCtx.state === "suspended") audioCtx.resume();
    } catch (e) { audioCtx = null; }
    return audioCtx;
  }

  function speakServer(text, lang) {
    stopSpeaking();
    var token = ++speakToken;
    fetch(api + "/tts", {
      method: "POST", credentials: "same-origin", headers: reqHeaders(),
      body: JSON.stringify({ conversation_id: state.conversationId })
    }).then(function (res) {
      if (!res.ok) throw new Error("tts " + res.status);
      return res.blob();
    }).then(function (blob) {
      if (token !== speakToken) return;
      audioUrl = URL.createObjectURL(blob);
      audioEl = new Audio(audioUrl);
      var ctx = ensureAudio(), analyser = null;
      if (ctx) {
        try {
          analyser = ctx.createAnalyser(); analyser.fftSize = 1024;
          ctx.createMediaElementSource(audioEl).connect(analyser);
          analyser.connect(ctx.destination);
        } catch (e) { analyser = null; }
      }
      audioEl.onplay = function () {
        if (token !== speakToken) return;
        root.classList.add("ea-speaking"); setStatus("speaking");
        if (analyser) {
          lip.analyser = analyser; lip.buf = new Uint8Array(analyser.fftSize); lip.on = true;
          if (!lip.raf) lip.raf = requestAnimationFrame(lipTick);
        } else { lipStart(text, 1, lang); }
      };
      audioEl.onended = audioEl.onerror = function () { if (token === speakToken) stopSpeaking(); };
      return audioEl.play();
    }).catch(function () {
      if (token === speakToken) speakBrowser(text, lang);   // fall back to the browser's voice
    });
  }

  // ---- browser voice
  function speakBrowser(text, lang) {
    if (!synth) return;
    var voice = pickVoice(lang);
    if (!voice) {
      if (!state.noVoiceShown[lang]) { state.noVoiceShown[lang] = true; addNote(UI[lang].noVoice); }
      return;
    }
    stopSpeaking();
    var token = ++speakToken, queue = chunks(text), rate = lang === "ar" ? 0.95 : 1;
    root.classList.add("ea-speaking"); setStatus("speaking");

    function next() {
      if (token !== speakToken) return;
      if (!queue.length) { finish(); return; }
      var part = queue.shift();
      var u = new SpeechSynthesisUtterance(part);
      u.voice = voice; u.lang = voice.lang; u.rate = rate; u.pitch = 1.05;
      u.onstart = function () { lipStart(part, rate, lang); };
      u.onboundary = function (e) { if (typeof e.charIndex === "number") lipSync(e.charIndex); };
      u.onend = function () { clearTimeout(safetyTimer); lipStop(); next(); };
      u.onerror = function () { clearTimeout(safetyTimer); lipStop(); next(); };
      // Some mobile browsers never fire onend: stop the mouth after the expected time.
      clearTimeout(safetyTimer);
      safetyTimer = setTimeout(function () { if (token === speakToken) { lipStop(); next(); } },
        (part.length / 11) * 1000 / rate + 2500);
      synth.speak(u);
    }
    function finish() {
      if (token !== speakToken) return;
      lipStop(); root.classList.remove("ea-speaking"); setStatus("ready");
    }
    next();
  }

  function stopSpeaking() {
    speakToken++;
    clearTimeout(safetyTimer);
    if (synth && (synth.speaking || synth.pending)) synth.cancel();
    if (audioEl) { try { audioEl.pause(); } catch (e) { /* already stopped */ } audioEl = null; }
    if (audioUrl) { URL.revokeObjectURL(audioUrl); audioUrl = null; }
    lip.analyser = null;
    lipStop(); root.classList.remove("ea-speaking");
    if (state.statusKey === "speaking") setStatus("ready");
  }

  // ------------------------------------------------------------------ speech-to-text
  var Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  var rec = null, listening = false;
  if (!Recognition) { micBtn.disabled = true; micBtn.title = UI[state.lang].noMic; }

  function startListening() {
    if (!Recognition) { addNote(UI[state.lang].noMic); return; }
    if (listening) { rec && rec.stop(); return; }
    stopSpeaking();
    if (!state.micNoticeShown) { state.micNoticeShown = true; addNote(UI[state.lang].micNotice); }
    rec = new Recognition();
    rec.lang = STT_LANG[state.lang] || "ar-PS";
    rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
    var finalText = "";
    rec.onstart = function () {
      listening = true; root.classList.add("ea-listening"); setStatus("listening");
      micBtn.title = UI[state.lang].micStop;
    };
    rec.onresult = function (e) {
      var interim = "";
      for (var i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) finalText += e.results[i][0].transcript;
        else interim += e.results[i][0].transcript;
      }
      input.value = (finalText + " " + interim).trim();
    };
    rec.onerror = function (e) {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") addNote(UI[state.lang].micDenied);
    };
    rec.onend = function () {
      listening = false; root.classList.remove("ea-listening"); setStatus("ready");
      micBtn.title = UI[state.lang].mic;
      var heard = finalText.trim() || input.value.trim();
      if (heard) sendText(heard);
    };
    try { rec.start(); } catch (err) { listening = false; }
  }

  // ------------------------------------------------------------------ idle life
  (function blinkLoop() {
    setTimeout(function () {
      if (!panel.hidden) {
        root.classList.add("ea-blink");
        setTimeout(function () { root.classList.remove("ea-blink"); }, 130);
      }
      blinkLoop();
    }, 2600 + Math.random() * 3200);
  })();

  // ------------------------------------------------------------------ open / close
  function open() {
    ensureAudio();
    panel.hidden = false; root.classList.add("ea-open");
    launcher.setAttribute("aria-expanded", "true");
    if (!state.conversationId) start();
    setTimeout(function () { input.focus(); }, 50);
  }
  function close() {
    stopSpeaking(); if (listening && rec) rec.abort();
    panel.hidden = true; root.classList.remove("ea-open");
    launcher.setAttribute("aria-expanded", "false"); launcher.focus();
  }

  launcher.addEventListener("click", open);
  closeBtn.addEventListener("click", close);
  root.addEventListener("keydown", function (e) { if (e.key === "Escape" && !panel.hidden) close(); });
  form.addEventListener("submit", function (e) { e.preventDefault(); sendText(input.value); });
  micBtn.addEventListener("click", startListening);
  humanBtn.addEventListener("click", function () { sendAction("handoff", UI[state.lang].human.replace("👤 ", "")); });
  voiceBtn.addEventListener("click", function () {
    state.voice = !state.voice; savePref("ea-voice", state.voice ? "1" : "0");
    voiceBtn.setAttribute("aria-pressed", String(state.voice));
    if (!state.voice) stopSpeaking();
    applyLang(state.lang);
  });
  if (!synth) { voiceBtn.disabled = true; voiceBtn.setAttribute("aria-pressed", "false"); }
  root.querySelectorAll(".ea-langs button").forEach(function (b) {
    b.addEventListener("click", function () {
      if (b.dataset.lang === state.lang) return;
      applyLang(b.dataset.lang);
      if (state.conversationId) sendAction("lang:" + b.dataset.lang, null);
    });
  });

  voiceBtn.setAttribute("aria-pressed", String(state.voice));
  applyLang(state.lang);
  if (/[?&]ea=open\b/.test(location.search)) open();

  // Small hook for tests and for the host page (nothing confidential inside).
  window.EliteAvatar = { open: open, close: close, send: sendText, setLang: applyLang, _lip: lip };
})();
