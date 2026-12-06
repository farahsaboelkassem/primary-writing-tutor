"""The microphone button page used by dictation.py, kept in Python so there is no extra folder to deploy.

It is the same page as dictation_component/index.html would be. dictation.py writes it out as a Streamlit
component when the app starts.
"""
PAGE_HTML = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body {
    margin: 0;
    padding: 0;
    background: transparent;
    font-family: 'Nunito', 'Fredoka', 'Trebuchet MS', system-ui, sans-serif;
    color: #2b2a4a;
  }
  .dict-wrap {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    padding: 4px 2px;
  }
  button.dict-btn {
    appearance: none;
    border: 0;
    border-radius: 14px;
    padding: 8px 14px;
    min-height: 40px;
    font-family: 'Fredoka', 'Nunito', system-ui, sans-serif;
    font-size: 0.96rem;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #7a72e6 0%, #6b63d9 100%);
    box-shadow: 0 4px 0 #4a43b0, 0 6px 14px rgba(20, 16, 60, 0.14);
    cursor: pointer;
    transition: transform 0.12s ease, box-shadow 0.12s ease, filter 0.12s ease;
  }
  button.dict-btn:hover:not(:disabled) {
    transform: translateY(-1px);
    filter: brightness(1.05);
  }
  button.dict-btn:active:not(:disabled) {
    transform: translateY(2px);
    box-shadow: 0 2px 0 #4a43b0;
  }
  button.dict-btn.recording {
    background: linear-gradient(135deg, #e04848 0%, #c42b2b 100%);
    box-shadow: 0 4px 0 #8f1d1d, 0 6px 14px rgba(140, 20, 20, 0.22);
    animation: pulseGlow 1.3s ease-in-out infinite;
  }
  button.dict-btn:disabled {
    background: #d8d5e7;
    box-shadow: 0 3px 0 #bcb8cf;
    color: #6f6b85;
    cursor: not-allowed;
  }
  .dict-status {
    font-size: 0.88rem;
    font-weight: 700;
    color: #5b5878;
  }
  .dict-live {
    width: 100%;
    font-size: 0.9rem;
    font-style: italic;
    color: #4a43b0;
    background: #f4f2ff;
    border-left: 3px solid #6b63d9;
    border-radius: 8px;
    padding: 6px 10px;
    display: none;
  }
  .dict-live.visible {
    display: block;
  }
  @keyframes pulseGlow {
    0%, 100% { filter: brightness(1); }
    50% { filter: brightness(1.12); }
  }
  @media (prefers-reduced-motion: reduce) {
    button.dict-btn.recording { animation: none; }
  }
</style>
</head>
<body>
<div class="dict-wrap" id="wrap">
  <button type="button" class="dict-btn" id="micBtn">🎤 Talk to write</button>
  <span class="dict-status" id="statusText"></span>
  <div class="dict-live" id="livePreview"></div>
</div>

<script>
(function () {
  var btn = document.getElementById("micBtn");
  var statusEl = document.getElementById("statusText");
  var liveEl = document.getElementById("livePreview");

  var args = {
    lang: "en-GB",
    show_hint: true,
    start_label: "🎤 Talk to write",
    stop_label: "⏹️ Stop and add my words"
  };

  var SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  var recognition = null;
  var listening = false;
  var finalTranscript = "";
  var interimTranscript = "";
  var stoppedManually = false;

  function postToStreamlit(type, payload) {
    var msg = { isStreamlitMessage: true, type: type };
    if (payload) {
      for (var k in payload) msg[k] = payload[k];
    }
    window.parent.postMessage(msg, "*");
  }

  function updateHeight() {
    var h = document.getElementById("wrap").offsetHeight + 10;
    postToStreamlit("streamlit:setFrameHeight", { height: h });
  }

  function setLive(text) {
    var clean = (text || "").trim();
    if (clean && listening) {
      liveEl.textContent = "Hearing: " + clean;
      liveEl.classList.add("visible");
    } else {
      liveEl.textContent = "";
      liveEl.classList.remove("visible");
    }
    updateHeight();
  }

  function renderUI() {
    if (!SpeechRecognition) {
      btn.disabled = true;
      btn.classList.remove("recording");
      btn.textContent = args.start_label || "🎤 Talk to write";
      statusEl.textContent = args.show_hint
        ? "Voice typing isn't available in this browser — you can type normally."
        : "";
      setLive("");
      updateHeight();
      return;
    }

    btn.disabled = false;
    if (listening) {
      btn.classList.add("recording");
      btn.textContent = args.stop_label || "⏹️ Stop and add my words";
      statusEl.textContent = "Listening... speak clearly, then press Stop.";
    } else {
      btn.classList.remove("recording");
      btn.textContent = args.start_label || "🎤 Talk to write";
      statusEl.textContent = args.show_hint ? "Uses your browser's mic (no AI tokens used)." : "";
    }
    setLive((finalTranscript + " " + interimTranscript).trim());
  }

  function sendSpokenText(rawText) {
    var cleaned = String(rawText || "").trim();
    if (!cleaned) return;
    postToStreamlit("streamlit:setComponentValue", {
      value: {
        id: Date.now() + "-" + Math.random().toString(36).slice(2, 9),
        text: cleaned
      },
      dataType: "json"
    });
  }

  function stopAndCommit() {
    stoppedManually = true;
    listening = false;
    if (recognition) {
      try { recognition.stop(); } catch (e) {}
    }
    var combined = (finalTranscript + " " + interimTranscript).trim();
    finalTranscript = "";
    interimTranscript = "";
    renderUI();
    if (combined) {
      sendSpokenText(combined);
    }
  }

  function startListening() {
    if (!SpeechRecognition) return;
    finalTranscript = "";
    interimTranscript = "";
    stoppedManually = false;

    recognition = new SpeechRecognition();
    recognition.lang = args.lang || "en-GB";
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onstart = function () {
      listening = true;
      renderUI();
    };

    recognition.onresult = function (event) {
      var interim = "";
      for (var i = event.resultIndex; i < event.results.length; i++) {
        var transcript = event.results[i][0].transcript || "";
        if (event.results[i].isFinal) {
          finalTranscript += (finalTranscript ? " " : "") + transcript.trim();
        } else {
          interim += (interim ? " " : "") + transcript.trim();
        }
      }
      interimTranscript = interim;
      setLive((finalTranscript + " " + interimTranscript).trim());
    };

    recognition.onerror = function (event) {
      var err = event && event.error ? event.error : "error";
      listening = false;
      interimTranscript = "";
      if (err === "not-allowed" || err === "service-not-allowed") {
        statusEl.textContent = "Microphone permission was blocked. Allow mic access in your browser.";
      } else if (err === "no-speech") {
        statusEl.textContent = "No speech heard — try pressing Talk to write again.";
      } else {
        statusEl.textContent = "Couldn't hear clearly (" + err + "). Try typing or try again.";
      }
      btn.classList.remove("recording");
      btn.textContent = args.start_label || "🎤 Talk to write";
      setLive("");
    };

    recognition.onend = function () {
      if (listening && !stoppedManually) {
        // Browser speech sessions sometimes pause automatically; restart if still active
        try {
          recognition.start();
          return;
        } catch (e) {}
      }
      listening = false;
      renderUI();
    };

    try {
      recognition.start();
    } catch (e) {
      listening = false;
      statusEl.textContent = "Microphone couldn't start. Check browser permissions.";
      renderUI();
    }
  }

  btn.addEventListener("click", function () {
    if (!SpeechRecognition) return;
    if (listening) {
      stopAndCommit();
    } else {
      startListening();
    }
  });

  window.addEventListener("message", function (event) {
    if (!event.data || event.data.type !== "streamlit:render") return;
    var nextArgs = event.data.args || {};
    for (var k in nextArgs) {
      args[k] = nextArgs[k];
    }
    if (!listening) {
      renderUI();
    } else {
      updateHeight();
    }
  });

  window.addEventListener("resize", updateHeight);
  renderUI();
  postToStreamlit("streamlit:componentReady", { apiVersion: 1 });
})();
</script>
</body>
</html>"""
