"""Studio Dashboard HTML/CSS/JS and Mobile/LAN `/join` Companion Page for Roshi's Live Chat MCP."""

from __future__ import annotations

STUDIO_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Roshi's Live Chat Studio</title>
  <link rel="icon" type="image/png" href="/assets/logo.png" />
  <link rel="manifest" href="/manifest.webmanifest" />
  <meta name="theme-color" content="#08101c" />
  <style>
    :root {
      --bg: #08101c;
      --bg2: #0d1728;
      --panel: #101d33;
      --panel2: #14243e;
      --border: rgba(212, 168, 83, 0.22);
      --border-soft: rgba(148, 163, 184, 0.16);
      --gold: #d4a853;
      --gold-soft: rgba(212, 168, 83, 0.16);
      --cyan: #38bdf8;
      --cyan-soft: rgba(56, 189, 248, 0.16);
      --green: #34d399;
      --rose: #fb7185;
      --text: #eef2ff;
      --muted: #94a3b8;
      --left-w: 295px;
      --right-w: 320px;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0; padding: 0; height: 100%; width: 100%; overflow: hidden;
      background: radial-gradient(circle at top right, #12223d 0%, var(--bg) 55%);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      font-size: 13px;
    }
    .app-shell { display: flex; flex-direction: column; height: 100vh; width: 100vw; overflow: hidden; }
    .topbar {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 8px 14px; background: rgba(8, 16, 28, 0.92);
      border-bottom: 1px solid var(--border); flex-shrink: 0; min-height: 50px;
    }
    .brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .brand img { width: 32px; height: 32px; object-fit: contain; }
    .brand-title { font-weight: 700; font-size: 15px; color: var(--gold); letter-spacing: 0.2px; white-space: nowrap; }
    .brand-sub { font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .top-actions { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
    .pill {
      display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
      border: 1px solid var(--border-soft); background: rgba(255,255,255,0.04); color: var(--text);
      font-size: 11px; font-weight: 600; cursor: pointer; transition: all 0.15s ease;
    }
    .pill:hover { border-color: var(--gold); background: var(--gold-soft); }
    .pill.active { border-color: var(--cyan); background: var(--cyan-soft); color: #e0f2fe; }
    .pill.live { border-color: var(--rose); background: rgba(251, 113, 133, 0.2); color: #fecdd3; }
    .pill.gold { border-color: var(--gold); background: var(--gold-soft); color: #fef3c7; }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--muted); display: inline-block; }
    .dot.ok { background: var(--green); box-shadow: 0 0 8px var(--green); }
    .dot.live { background: var(--rose); box-shadow: 0 0 10px var(--rose); animation: pulse 1.2s infinite; }
    @keyframes pulse { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.45; transform: scale(1.25); } }

    .workspace { display: flex; flex: 1; min-height: 0; width: 100%; overflow: hidden; }
    .rail {
      background: rgba(13, 23, 40, 0.88); display: flex; flex-direction: column; min-height: 0;
      overflow: hidden; flex-shrink: 0; transition: width 0.14s ease;
    }
    .rail-left { width: var(--left-w); border-right: 1px solid var(--border-soft); }
    .rail-right { width: var(--right-w); border-left: 1px solid var(--border-soft); }
    .rail.collapsed { width: 0 !important; border: none !important; overflow: hidden; }
    .splitter {
      width: 5px; cursor: col-resize; background: transparent; flex-shrink: 0;
      transition: background 0.15s ease;
    }
    .splitter:hover, .splitter.dragging { background: rgba(212, 168, 83, 0.45); }
    .splitter.hidden { display: none; }

    .rail-scroll { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 12px; }
    .section-card {
      background: var(--panel); border: 1px solid var(--border-soft); border-radius: 12px;
      padding: 10px 12px; display: flex; flex-direction: column; gap: 8px;
    }
    .section-head {
      display: flex; align-items: center; justify-content: space-between;
      font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; color: var(--gold); font-weight: 700;
    }

    .center-stage {
      flex: 1; min-width: 0; min-height: 0; display: flex; flex-direction: column;
      overflow: hidden; padding: 10px 12px; gap: 10px;
    }

    /* AI Video Stage */
    .video-stage {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 10px;
      background: linear-gradient(160deg, rgba(16, 29, 51, 0.92), rgba(8, 16, 28, 0.95));
      border: 1px solid var(--border); border-radius: 14px; padding: 10px; flex-shrink: 0;
    }
    .avatar-card {
      position: relative; border-radius: 12px; overflow: hidden; background: #060b14;
      border: 1px solid rgba(56, 189, 248, 0.28); aspect-ratio: 16 / 9; max-height: 250px;
      display: flex; align-items: center; justify-content: center;
    }
    .avatar-card.speaking { border-color: var(--gold); box-shadow: 0 0 22px rgba(212, 168, 83, 0.32); }
    .avatar-card canvas { width: 100%; height: 100%; display: block; object-fit: cover; }
    .avatar-overlay {
      position: absolute; left: 10px; bottom: 8px; right: 10px;
      display: flex; align-items: center; justify-content: space-between; gap: 8px; pointer-events: none;
    }
    .avatar-tag {
      background: rgba(8, 16, 28, 0.82); backdrop-filter: blur(6px);
      border: 1px solid var(--border); padding: 3px 9px; border-radius: 999px;
      font-size: 11px; font-weight: 600; color: var(--text);
    }
    .meter-bar {
      width: 90px; height: 6px; background: rgba(255,255,255,0.12); border-radius: 999px; overflow: hidden;
    }
    .meter-fill { height: 100%; width: 4%; background: linear-gradient(90deg, var(--cyan), var(--gold)); transition: width 0.08s linear; }

    /* Mode Controls Bar */
    .controls-bar {
      display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
      background: var(--panel); border: 1px solid var(--border-soft); border-radius: 12px;
      padding: 8px 10px; flex-shrink: 0;
    }
    .ctrl-group { display: flex; align-items: center; gap: 5px; }
    .ctrl-label { font-size: 11px; color: var(--muted); font-weight: 600; }
    select, input, textarea {
      background: #0a1322; color: var(--text); border: 1px solid var(--border-soft);
      border-radius: 8px; padding: 5px 8px; font-size: 12px; outline: none;
    }
    select:focus, input:focus, textarea:focus { border-color: var(--cyan); }
    .btn {
      background: rgba(56, 189, 248, 0.14); color: var(--text); border: 1px solid rgba(56, 189, 248, 0.35);
      border-radius: 8px; padding: 6px 11px; font-size: 12px; font-weight: 600; cursor: pointer;
      transition: all 0.15s ease;
    }
    .btn:hover { background: rgba(56, 189, 248, 0.25); }
    .btn.gold { background: rgba(212, 168, 83, 0.18); border-color: var(--gold); color: #fef3c7; }
    .btn.gold:hover { background: rgba(212, 168, 83, 0.32); }
    .btn.danger { background: rgba(251, 113, 133, 0.18); border-color: var(--rose); color: #fecdd3; }
    .btn.sm { padding: 3px 8px; font-size: 11px; }

    /* Transcript Stream */
    .transcript-wrap {
      flex: 1; min-height: 0; display: flex; flex-direction: column;
      background: var(--panel); border: 1px solid var(--border-soft); border-radius: 12px; overflow: hidden;
    }
    .partial-banner {
      padding: 6px 12px; background: rgba(56, 189, 248, 0.1); border-bottom: 1px solid var(--border-soft);
      font-size: 12px; color: #bae6fd; display: none; align-items: center; justify-content: space-between;
    }
    .partial-banner.visible { display: flex; }
    .transcript-list { flex: 1; overflow-y: auto; padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }
    .turn {
      background: rgba(8, 16, 28, 0.65); border: 1px solid var(--border-soft); border-left: 3px solid var(--cyan);
      border-radius: 10px; padding: 8px 10px; display: flex; flex-direction: column; gap: 4px;
    }
    .turn.ai { border-left-color: var(--gold); background: rgba(212, 168, 83, 0.08); }
    .turn-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 11px; }
    .turn-speaker { font-weight: 700; color: var(--text); display: flex; align-items: center; gap: 6px; }
    .badge {
      font-size: 10px; padding: 1px 6px; border-radius: 999px; background: rgba(255,255,255,0.08); color: var(--muted);
    }
    .turn-text { font-size: 13px; line-height: 1.45; color: #f8fafc; }

    .composer {
      display: flex; gap: 8px; padding: 8px 10px; border-top: 1px solid var(--border-soft); background: rgba(8, 16, 28, 0.8);
    }
    .composer input { flex: 1; }

    .list-item {
      padding: 7px 9px; border-radius: 9px; border: 1px solid var(--border-soft);
      background: rgba(8, 16, 28, 0.55); display: flex; flex-direction: column; gap: 4px; cursor: pointer;
    }
    .list-item.active { border-color: var(--gold); background: var(--gold-soft); }
    .row-between { display: flex; align-items: center; justify-content: space-between; gap: 6px; }

    /* Zen Mokugyo Loader */
    .mokugyo-loader {
      display: none; position: fixed; inset: 0; background: rgba(8, 16, 28, 0.78); backdrop-filter: blur(5px);
      z-index: 90; align-items: center; justify-content: center; flex-direction: column; gap: 14px;
    }
    .mokugyo-loader.visible { display: flex; }
    .mokugyo-stage { position: relative; width: 120px; height: 110px; }
    .mokugyo-body { position: absolute; bottom: 0; left: 10px; width: 100px; height: auto; animation: mokuPulse 1.1s ease-in-out infinite; }
    .mokugyo-mallet { position: absolute; top: 0; right: 2px; width: 74px; transform-origin: 85% 75%; animation: malletTap 1.1s ease-in-out infinite; }
    @keyframes malletTap { 0%, 100% { transform: rotate(-22deg); } 45% { transform: rotate(8deg); } }
    @keyframes mokuPulse { 0%, 40%, 100% { transform: scale(1); } 50% { transform: scale(1.04); filter: drop-shadow(0 0 12px rgba(212,168,83,0.65)); } }

    /* Theater & Immersive Fullscreen */
    body.theater .rail, body.theater .splitter { display: none !important; }
    body.immersive .topbar { padding: 4px 10px; min-height: 38px; }
    body.immersive .rail, body.immersive .splitter { display: none !important; }
    .exit-immersive {
      display: none; position: fixed; top: 10px; right: 14px; z-index: 95;
    }
    body.immersive .exit-immersive { display: inline-flex; }

    /* Origin-Guarded PWA Install Modal */
    .modal-backdrop {
      display: none; position: fixed; inset: 0; background: rgba(4, 9, 18, 0.72);
      z-index: 80; align-items: center; justify-content: center;
    }
    .modal-backdrop.visible { display: flex; }
    .modal-card {
      width: min(440px, 92vw); background: var(--panel); border: 1px solid var(--gold);
      border-radius: 16px; padding: 18px; display: flex; flex-direction: column; gap: 12px;
      box-shadow: 0 20px 60px rgba(0,0,0,0.6);
    }
    .qr-box { background: #fff; padding: 8px; border-radius: 10px; width: 168px; height: 168px; margin: 0 auto; display: flex; align-items: center; justify-content: center; }
    .qr-box svg { width: 100%; height: 100%; }
  </style>
</head>
<body>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand">
        <img src="/assets/logo.png" alt="Roshi Live Chat" />
        <div>
          <div class="brand-title">Roshi's Live Chat Studio</div>
          <div class="brand-sub" id="topSub">Streaming Nemotron-3-Diarization · Hardware AEC · Multi-Mic & LAN · 3-Tier AI Video</div>
        </div>
      </div>
      <div class="top-actions">
        <button class="pill" id="btnToggleLeft" title="Toggle Rooms & Participants Rail">☰ Left</button>
        <button class="pill" id="btnToggleRight" title="Toggle Queue, Hardware & LAN QR Rail">Right ☰</button>
        <button class="pill" id="btnTheater" title="Theater Mode (T)">🎬 Theater</button>
        <button class="pill" id="btnFullscreen" title="Immersive Fullscreen (F)">⛶ Fullscreen</button>
        <button class="pill" id="btnHostingMode"><span class="dot" id="hostingDot"></span><span id="hostingLabel">LOCAL ONLY</span></button>
        <button class="pill gold" id="btnInstallApp" style="display:none;">⬇ Install App</button>
      </div>
    </header>

    <div class="workspace">
      <!-- LEFT RAIL -->
      <aside class="rail rail-left" id="leftRail">
        <div class="rail-scroll">
          <div class="section-card">
            <div class="section-head">
              <span>Live Rooms</span>
              <button class="btn sm gold" id="btnNewRoom">+ New</button>
            </div>
            <div id="roomsList" style="display:flex;flex-direction:column;gap:6px;"></div>
          </div>

          <div class="section-card">
            <div class="section-head">
              <span>Participants & Mic Routing</span>
              <button class="btn sm" id="btnAddPart">+ Person</button>
            </div>
            <div id="participantsList" style="display:flex;flex-direction:column;gap:6px;"></div>
          </div>

          <div class="section-card">
            <div class="section-head">
              <span>AI Identities</span>
              <button class="btn sm" id="btnSyncMeet">Sync Meet</button>
            </div>
            <div id="identitiesList" style="display:flex;flex-direction:column;gap:6px;"></div>
          </div>
        </div>
      </aside>

      <div class="splitter" id="leftSplitter" title="Drag to resize · Double-click to reset"></div>

      <!-- CENTER STAGE -->
      <main class="center-stage">
        <section class="video-stage" id="videoStage"></section>

        <section class="controls-bar">
          <button class="btn gold" id="btnCaptureToggle">🎙 Start Live Mic</button>
          <button class="btn danger" id="btnBargeStop" title="Interrupt active AI speech immediately">⏹ Stop AI</button>

          <div class="ctrl-group">
            <span class="ctrl-label">Room:</span>
            <select id="selAudioMode">
              <option value="hybrid">Hybrid (AEC + Mics + LAN)</option>
              <option value="shared_mic_diarized">Shared Mic + Diarization</option>
              <option value="multi_mic_per_person">Multi-Mic Per Person</option>
            </select>
          </div>

          <div class="ctrl-group">
            <span class="ctrl-label">AI:</span>
            <select id="selAiMode">
              <option value="live_conversational">Full-Duplex Live</option>
              <option value="wake_word_or_direct">Wake-Word / Direct</option>
              <option value="whisper_approval">Whisper Approval</option>
              <option value="listen_and_transcribe">Scribe Only (Silent)</option>
            </select>
          </div>

          <div class="ctrl-group">
            <span class="ctrl-label">Brain:</span>
            <select id="selBrainMode">
              <option value="both">Both (Local + MCP)</option>
              <option value="local_brain">Local iGPU/NPU</option>
              <option value="mcp_agent_only">MCP / Agent Board</option>
              <option value="off">Off</option>
            </select>
          </div>

          <button class="pill" id="btnAec">AEC: ON</button>
          <button class="pill" id="btnRadio">Radio 10s: OFF</button>
          <button class="btn sm" id="btnExport">Export SHA-256</button>
        </section>

        <section class="transcript-wrap">
          <div class="partial-banner" id="partialBanner">
            <span id="partialText">Listening...</span>
            <span class="badge">LIVE STREAMING</span>
          </div>
          <div class="transcript-list" id="transcriptList"></div>
          <div class="composer">
            <input id="msgSpeaker" style="max-width:130px;" value="Host" placeholder="Your name" />
            <input id="msgInput" placeholder="Speak into mic or type a message to the room (Enter to send)..." />
            <button class="btn" id="btnSendMsg">Send</button>
            <button class="btn gold" id="btnAiSpeakPrompt" title="Have AI speak this text directly">Speak as AI</button>
          </div>
        </section>
      </main>

      <div class="splitter" id="rightSplitter" title="Drag to resize · Double-click to reset"></div>

      <!-- RIGHT RAIL -->
      <aside class="rail rail-right" id="rightRail">
        <div class="rail-scroll">
          <div class="section-card">
            <div class="section-head">
              <span>Whisper Approval Queue</span>
              <span class="badge" id="queueCount">0</span>
            </div>
            <div id="queueList" style="display:flex;flex-direction:column;gap:6px;"></div>
          </div>

          <div class="section-card">
            <div class="section-head">
              <span>Multi-Device LAN Join</span>
              <span class="badge" id="lanBadge">OFF</span>
            </div>
            <div id="lanShareArea" style="display:flex;flex-direction:column;gap:8px;">
              <div style="color:var(--muted);font-size:12px;">Enable Intranet (LAN) to let phones, tablets, or laptops scan a QR code and join this live room with their own mic & video view.</div>
              <button class="btn gold" id="btnEnableLan">Enable Intranet LAN Join</button>
            </div>
          </div>

          <div class="section-card">
            <div class="section-head">
              <span>Runtime & Hardware</span>
              <button class="btn sm" id="btnRefreshDoctor">Refresh</button>
            </div>
            <div id="doctorBox" style="display:flex;flex-direction:column;gap:5px;font-size:12px;color:var(--muted);"></div>
          </div>
        </div>
      </aside>
    </div>
  </div>

  <button class="pill gold exit-immersive" id="btnExitImmersive">✕ Exit Fullscreen (Esc)</button>

  <div class="mokugyo-loader" id="mokugyoLoader">
    <div class="mokugyo-stage">
      <img class="mokugyo-body" src="/assets/mokugyo.png" alt="" />
      <img class="mokugyo-mallet" src="/assets/mokugyo-mallet.png" alt="" />
    </div>
    <div id="loaderLabel" style="color:var(--gold);font-weight:600;letter-spacing:0.4px;">Warming Nemotron Streaming Engine...</div>
  </div>

  <div class="modal-backdrop" id="installModal">
    <div class="modal-card">
      <div style="display:flex;align-items:center;gap:10px;">
        <img src="/assets/logo.png" style="width:42px;height:42px;object-fit:contain;" />
        <div>
          <div style="font-size:15px;font-weight:700;color:var(--gold);">Install Roshi's Live Chat Studio</div>
          <div style="font-size:12px;color:var(--muted);">Launch as a native chromeless desktop app on https://roshi.livechat.local/</div>
        </div>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;">
        <button class="btn" id="btnDismissInstall">Not now</button>
        <button class="btn gold" id="btnConfirmInstall">Install Desktop App</button>
      </div>
    </div>
  </div>

  <audio id="aiAudioEl" style="display:none;"></audio>

  <script>
    const state = {
      rooms: [],
      activeRoomId: "",
      roomState: null,
      devices: { inputs: [], outputs: [] },
      identities: [],
      doctor: null,
      hosting: null,
      sse: null,
      speaking: {},
      earPerkUntil: {},
      deferredPrompt: null,
      avatarImages: {},
      micDb: -96,
    };

    const $ = (id) => document.getElementById(id);
    const esc = (s) => String(s || "").replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

    async function api(path, opts = {}) {
      const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
      const resp = await fetch(path, Object.assign({}, opts, { headers }));
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
      return data;
    }

    function showLoader(msg) {
      $("loaderLabel").textContent = msg || "Loading...";
      $("mokugyoLoader").classList.add("visible");
    }
    function hideLoader() { $("mokugyoLoader").classList.remove("visible"); }

    // ── Resizable & Collapsible Studio Layout + Theater & Fullscreen ──────
    function initLayoutControls() {
      const leftRail = $("leftRail"), rightRail = $("rightRail");
      const leftSplit = $("leftSplitter"), rightSplit = $("rightSplitter");
      const savedL = localStorage.getItem("rlc_left_w");
      const savedR = localStorage.getItem("rlc_right_w");
      if (savedL) document.documentElement.style.setProperty("--left-w", savedL + "px");
      if (savedR) document.documentElement.style.setProperty("--right-w", savedR + "px");

      function bindSplitter(splitter, varName, storageKey, isRight) {
        let dragging = false;
        splitter.addEventListener("mousedown", (e) => { dragging = true; splitter.classList.add("dragging"); e.preventDefault(); });
        window.addEventListener("mousemove", (e) => {
          if (!dragging) return;
          const w = isRight ? Math.max(230, Math.min(520, window.innerWidth - e.clientX)) : Math.max(220, Math.min(480, e.clientX));
          document.documentElement.style.setProperty(varName, w + "px");
          localStorage.setItem(storageKey, String(Math.round(w)));
        });
        window.addEventListener("mouseup", () => { dragging = false; splitter.classList.remove("dragging"); });
        splitter.addEventListener("dblclick", () => {
          const def = isRight ? 320 : 295;
          document.documentElement.style.setProperty(varName, def + "px");
          localStorage.setItem(storageKey, String(def));
        });
      }
      bindSplitter(leftSplit, "--left-w", "rlc_left_w", false);
      bindSplitter(rightSplit, "--right-w", "rlc_right_w", true);

      $("btnToggleLeft").onclick = () => {
        leftRail.classList.toggle("collapsed");
        leftSplit.classList.toggle("hidden", leftRail.classList.contains("collapsed"));
      };
      $("btnToggleRight").onclick = () => {
        rightRail.classList.toggle("collapsed");
        rightSplit.classList.toggle("hidden", rightRail.classList.contains("collapsed"));
      };
      $("btnTheater").onclick = () => {
        document.body.classList.toggle("theater");
        $("btnTheater").classList.toggle("active", document.body.classList.contains("theater"));
      };
      async function toggleFullscreen() {
        if (!document.fullscreenElement) {
          await document.documentElement.requestFullscreen().catch(() => {});
        } else {
          await document.exitFullscreen().catch(() => {});
        }
      }
      $("btnFullscreen").onclick = toggleFullscreen;
      $("btnExitImmersive").onclick = () => document.exitFullscreen().catch(() => {});
      document.addEventListener("fullscreenchange", () => {
        const fs = Boolean(document.fullscreenElement);
        document.body.classList.toggle("immersive", fs);
        $("btnFullscreen").classList.toggle("active", fs);
      });
      document.addEventListener("keydown", (e) => {
        if (["INPUT", "TEXTAREA", "SELECT"].includes((e.target || {}).tagName)) return;
        if (e.key === "t" || e.key === "T") $("btnTheater").click();
        if (e.key === "f" || e.key === "F") toggleFullscreen();
      });
    }

    // ── Real-Time 24fps AI Talking-Head Canvas Renderer ───────────────────
    function renderVideoStage() {
      const stage = $("videoStage");
      const rs = state.roomState;
      if (!rs) return;
      const aiParts = (rs.participants || []).filter(p => p.is_ai);
      const list = aiParts.length ? aiParts : [{ identity_id: "ai", display_name: "AI Partner", accent_color: "#d4a853" }];
      stage.innerHTML = list.map(p => {
        const iid = p.identity_id || "ai";
        return `
          <div class="avatar-card" id="card-${esc(iid)}">
            <canvas id="canvas-${esc(iid)}" width="480" height="270"></canvas>
            <div class="avatar-overlay">
              <span class="avatar-tag">✦ ${esc(p.display_name)} <span style="color:var(--gold);font-size:10px;">AI</span></span>
              <div class="meter-bar"><div class="meter-fill" id="meter-${esc(iid)}"></div></div>
            </div>
          </div>`;
      }).join("");
      list.forEach(p => {
        const iid = p.identity_id || "ai";
        if (!state.avatarImages[iid] && p.avatar_url) {
          const img = new Image();
          img.crossOrigin = "anonymous";
          img.src = p.avatar_url;
          img.onload = () => { state.avatarImages[iid] = img; };
        }
      });
    }

    function animateAvatars() {
      const now = performance.now() / 1000;
      const rs = state.roomState;
      const aiParts = rs ? (rs.participants || []).filter(p => p.is_ai) : [];
      const list = aiParts.length ? aiParts : [{ identity_id: "ai", display_name: "AI Partner", accent_color: "#d4a853" }];

      for (const p of list) {
        const iid = p.identity_id || "ai";
        const canvas = document.getElementById(`canvas-${iid}`);
        if (!canvas) continue;
        const ctx = canvas.getContext("2d");
        const w = canvas.width, h = canvas.height;
        ctx.clearRect(0, 0, w, h);

        const sp = state.speaking[iid];
        let open = 0, wide = 0, isSpeaking = false;
        if (sp && sp.visemes && sp.visemes.frames && sp.visemes.frames.length) {
          const elapsed = now - sp.startPerf;
          const idx = Math.floor(elapsed * (sp.visemes.fps || 20));
          if (idx >= 0 && idx < sp.visemes.frames.length) {
            open = sp.visemes.frames[idx].open || 0;
            wide = sp.visemes.frames[idx].wide || 0;
            isSpeaking = true;
          } else if (elapsed > (sp.visemes.duration_sec || 0) + 0.4) {
            delete state.speaking[iid];
          }
        }
        const card = document.getElementById(`card-${iid}`);
        if (card) card.classList.toggle("speaking", isSpeaking);
        const meter = document.getElementById(`meter-${iid}`);
        if (meter) {
          const pct = isSpeaking ? Math.min(100, Math.max(12, Math.round(open * 100))) : Math.max(4, Math.min(100, Math.round((state.micDb + 65) * 2.2)));
          meter.style.width = pct + "%";
        }

        // Background glow
        const grad = ctx.createRadialGradient(w * 0.5, h * 0.45, 20, w * 0.5, h * 0.5, w * 0.6);
        grad.addColorStop(0, isSpeaking ? "rgba(212,168,83,0.34)" : "rgba(56,189,248,0.18)");
        grad.addColorStop(1, "#060c18");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        const perk = (state.earPerkUntil[iid] || 0) > now ? -4.5 : 0;
        const swayX = Math.sin(now * 1.1) * 2.2;
        const breatheY = Math.sin(now * 1.9) * 1.8 + perk;
        const img = state.avatarImages[iid];
        if (img && img.complete && img.naturalWidth > 0) {
          const scale = Math.max(w / img.naturalWidth, h / img.naturalHeight);
          const dw = img.naturalWidth * scale;
          const dh = img.naturalHeight * scale;
          const dx = (w - dw) / 2 + swayX;
          const dy = (h - dh) / 2 + breatheY;
          ctx.drawImage(img, dx, dy, dw, dh);

          // Anatomical jaw-slice animation during speech
          if (open > 0.04) {
            const jawDrop = open * 9.5;
            const mouthY = h * 0.66 + breatheY;
            ctx.save();
            ctx.beginPath();
            ctx.ellipse(w * 0.5 + swayX, mouthY, 22 + wide * 10, 4 + jawDrop, 0, 0, Math.PI * 2);
            ctx.fillStyle = "rgba(22, 10, 14, 0.72)";
            ctx.fill();
            ctx.restore();
          }

          // Smooth curved eyelid blink every ~4.2s
          const blinkPhase = (now % 4.3);
          if (blinkPhase > 4.12) {
            const b = Math.sin(((blinkPhase - 4.12) / 0.18) * Math.PI);
            ctx.fillStyle = `rgba(14, 22, 36, ${0.42 * b})`;
            ctx.beginPath();
            ctx.ellipse(w * 0.41 + swayX, h * 0.43 + breatheY, 16, 6 * b, 0, 0, Math.PI * 2);
            ctx.ellipse(w * 0.59 + swayX, h * 0.43 + breatheY, 16, 6 * b, 0, 0, Math.PI * 2);
            ctx.fill();
          }
        } else {
          // Crisp fallback glowing Zen orb avatar
          ctx.beginPath();
          ctx.arc(w / 2 + swayX, h / 2 + breatheY, 54 + open * 12, 0, Math.PI * 2);
          ctx.strokeStyle = isSpeaking ? "#d4a853" : "#38bdf8";
          ctx.lineWidth = 4;
          ctx.stroke();
          ctx.fillStyle = "#eef2ff";
          ctx.font = "700 22px system-ui";
          ctx.textAlign = "center";
          ctx.fillText((p.display_name || "AI").slice(0, 12), w / 2, h / 2 + 8);
        }
      }
      requestAnimationFrame(animateAvatars);
    }

    // ── Renderers ─────────────────────────────────────────────────────────
    function renderRooms() {
      $("roomsList").innerHTML = state.rooms.map(r => `
        <div class="list-item ${r.room_id === state.activeRoomId ? 'active' : ''}" onclick="selectRoom('${esc(r.room_id)}')">
          <div class="row-between">
            <strong style="color:var(--text);">${esc(r.title)}</strong>
            <span class="badge">${esc(r.status)}</span>
          </div>
          <div style="font-size:11px;color:var(--muted);">${esc(r.audio_mode)} · ${r.utterance_count || 0} turns</div>
        </div>
      `).join("") || `<div style="color:var(--muted);">No rooms yet.</div>`;
    }

    function renderParticipants() {
      const rs = state.roomState;
      if (!rs) return;
      const parts = rs.participants || [];
      $("participantsList").innerHTML = parts.map(p => {
        const sub = p.is_ai
          ? `AI · ${p.voice_profile || 'Kokoro'}`
          : [p.role, p.diar_cluster ? `Cluster ${p.diar_cluster}` : "", p.mic_device_name ? `Mic: ${p.mic_device_name}` : p.source_type].filter(Boolean).join(" · ");
        return `
          <div class="list-item">
            <div class="row-between">
              <span style="font-weight:700;color:${p.is_ai ? 'var(--gold)' : 'var(--cyan)'};">${esc(p.display_name)}</span>
              <button class="btn sm" onclick="removeParticipant('${esc(p.participant_id)}')">✕</button>
            </div>
            <div style="font-size:11px;color:var(--muted);">${esc(sub)}</div>
          </div>`;
      }).join("") || `<div style="color:var(--muted);">Add people or start talking to auto-detect speakers via Nemotron.</div>`;
    }

    function renderIdentities() {
      $("identitiesList").innerHTML = state.identities.map(id => `
        <div class="list-item">
          <div class="row-between">
            <strong>${esc(id.display_name)}</strong>
            <span class="badge">${id.avatar_exists ? 'Portrait Ready' : 'Orb'}</span>
          </div>
          <div style="font-size:11px;color:var(--muted);">${esc(id.voice_profile || id.kokoro_voice || 'af_heart')} · ${esc(id.video_mode)}</div>
        </div>
      `).join("") || `<div style="color:var(--muted);">Click Sync Meet to import your AI portraits & voices.</div>`;
    }

    function renderControls() {
      const rs = state.roomState;
      if (!rs) return;
      const r = rs.room;
      $("selAudioMode").value = r.audio_mode;
      $("selAiMode").value = r.ai_mode;
      $("selBrainMode").value = r.voice_brain_mode;
      $("btnAec").textContent = `AEC: ${r.aec_enabled ? 'ON' : 'OFF'}`;
      $("btnAec").classList.toggle("active", Boolean(r.aec_enabled));
      $("btnRadio").textContent = `Radio 10s: ${r.radio_mode ? 'ON' : 'OFF'}`;
      $("btnRadio").classList.toggle("active", Boolean(r.radio_mode));
      const capBtn = $("btnCaptureToggle");
      capBtn.textContent = rs.capturing ? "⏹ Stop Live Mic" : "🎙 Start Live Mic";
      capBtn.classList.toggle("danger", Boolean(rs.capturing));
      capBtn.classList.toggle("gold", !rs.capturing);
    }

    function renderTranscript() {
      const rs = state.roomState;
      if (!rs) return;
      const list = $("transcriptList");
      const utts = rs.utterances || [];
      list.innerHTML = utts.map(u => {
        const ts = (u.started_at || "").slice(11, 19);
        const cluster = u.raw_diar_cluster ? `<span class="badge">${esc(u.raw_diar_cluster)}</span>` : "";
        const relabelBtn = !u.is_ai ? `<button class="btn sm" onclick="promptRelabel('${esc(u.utterance_id)}','${esc(u.raw_diar_cluster || '')}','${esc(u.speaker_name)}')">Rename</button>` : "";
        return `
          <div class="turn ${u.is_ai ? 'ai' : ''}">
            <div class="turn-head">
              <div class="turn-speaker">
                <span>${esc(u.speaker_name)}</span>
                <span class="badge">${esc(u.speaker_role)}</span>
                ${cluster}
                <span class="badge">${esc(u.source_channel)}</span>
              </div>
              <div style="display:flex;align-items:center;gap:6px;color:var(--muted);">
                <span>${esc(ts)}</span>
                ${relabelBtn}
              </div>
            </div>
            <div class="turn-text">${esc(u.text)}</div>
          </div>`;
      }).join("") || `<div style="color:var(--muted);padding:16px;text-align:center;">Click <strong>Start Live Mic</strong> or type below to start your bidirectional Nemotron diarized room.</div>`;
      list.scrollTop = list.scrollHeight;
    }

    function renderQueue() {
      const rs = state.roomState;
      const items = (rs && rs.speech_queue) || [];
      $("queueCount").textContent = String(items.length);
      $("queueList").innerHTML = items.map(q => `
        <div class="list-item">
          <div class="row-between">
            <strong style="color:var(--gold);">${esc(q.speaker_name)}</strong>
            <span class="badge">${esc(q.owner_agent || 'brain')}</span>
          </div>
          <div style="font-size:12px;">${esc(q.text)}</div>
          <div style="display:flex;gap:6px;margin-top:4px;">
            <button class="btn sm gold" onclick="approveQueue('${esc(q.item_id)}')">Approve & Speak</button>
            <button class="btn sm" onclick="dismissQueue('${esc(q.item_id)}')">Dismiss</button>
          </div>
        </div>
      `).join("") || `<div style="color:var(--muted);font-size:12px;">No pending whispered replies.</div>`;
    }

    function renderDoctor() {
      const d = state.doctor;
      if (!d) return;
      const n = d.nemotron || {};
      const ls = d.lipsync || {};
      const br = d.voice_brain || {};
      const eco = d.ecosystem || {};
      $("doctorBox").innerHTML = `
        <div><strong>Nemotron ASR+Diar:</strong> <span style="color:${n.ready ? 'var(--green)' : 'var(--rose)'};">${n.ready ? (n.worker_running ? 'WARM ON GPU' : 'READY') : 'MISSING'}</span></div>
        <div><strong>Windows AEC:</strong> <span style="color:${d.aec_supported ? 'var(--green)' : 'var(--muted)'};">${d.aec_supported ? 'SUPPORTED' : 'STANDARD MIC'}</span> · Mics: ${(d.audio_devices?.inputs || []).length}</div>
        <div><strong>3-Tier Video:</strong> <span style="color:var(--cyan);">${esc(ls.recommended_tier || 'tier1_no_gpu')}</span></div>
        <div><strong>Voice Brain:</strong> <span style="color:${br.openvino_venv_ready ? 'var(--green)' : 'var(--gold)'};">${br.openvino_venv_ready ? 'OpenVINO iGPU/NPU Ready' : 'Model Manager / MCP'}</span></div>
        <div><strong>Speech Daemon:</strong> <span style="color:${eco.speech_daemon?.online ? 'var(--green)' : 'var(--rose)'};">${eco.speech_daemon?.online ? 'ONLINE' : 'OFFLINE'}</span></div>
        <div><strong>Agent Board:</strong> <span style="color:${eco.agent_board?.online ? 'var(--green)' : 'var(--muted)'};">${eco.agent_board?.online ? 'ONLINE' : 'OFFLINE'}</span></div>
      `;
    }

    async function refreshHostingAndLan() {
      const h = await api("/api/v1/hosting");
      state.hosting = h;
      const isLan = h.mode === "intranet";
      $("hostingLabel").textContent = isLan ? "INTRANET (LAN)" : "LOCAL ONLY";
      $("hostingDot").className = "dot " + (isLan ? "ok" : "");
      $("lanBadge").textContent = isLan ? "ACTIVE" : "OFF";
      if (!isLan) {
        $("lanShareArea").innerHTML = `
          <div style="color:var(--muted);font-size:12px;">Enable Intranet (LAN) so phones, tablets, or laptops can scan a QR code and join this live room.</div>
          <button class="btn gold" onclick="toggleHostingMode()">Enable Intranet LAN Join</button>`;
        return;
      }
      try {
        const share = await api("/api/v1/hosting/share");
        const pairUrl = share.mdns_url || share.ip_url || "";
        const joinUrl = pairUrl ? pairUrl.replace("/#pair=", "/join#pair=") : "";
        $("lanShareArea").innerHTML = `
          <div class="qr-box">${share.qr_svg || ''}</div>
          <div style="font-size:11px;color:var(--muted);word-break:break-all;">Scan on phone/laptop to join live room:<br/><strong style="color:var(--cyan);">${esc((share.mdns_host || share.ip_url || '').replace(/#pair=.*/, '/join'))}</strong></div>
          <div style="display:flex;gap:6px;">
            <button class="btn sm" onclick="navigator.clipboard.writeText('${esc(joinUrl)}')">Copy Join Link</button>
            <button class="btn sm danger" onclick="toggleHostingMode()">Disable LAN</button>
          </div>`;
      } catch (e) {
        $("lanShareArea").innerHTML = `<div style="color:var(--muted);">LAN active (open from host to view QR).</div>`;
      }
    }

    async function toggleHostingMode() {
      const next = (state.hosting && state.hosting.mode === "intranet") ? "local_only" : "intranet";
      await api("/api/v1/hosting", { method: "POST", body: JSON.stringify({ mode: next, require_auth: true }) });
      await refreshHostingAndLan();
    }

    // ── SSE Event Subscription ────────────────────────────────────────────
    function connectRoomSse(roomId) {
      if (state.sse) { state.sse.close(); state.sse = null; }
      const es = new EventSource(`/api/v1/rooms/${encodeURIComponent(roomId)}/events`);
      state.sse = es;
      es.onmessage = (ev) => {
        try {
          const pkt = JSON.parse(ev.data);
          handleRoomEvent(pkt);
        } catch {}
      };
    }

    function handleRoomEvent(pkt) {
      const { event, data } = pkt;
      if (event === "audio_level") {
        state.micDb = data.db ?? -96;
      } else if (event === "ear_perk") {
        const rs = state.roomState;
        ((rs && rs.participants) || []).filter(p => p.is_ai).forEach(p => {
          state.earPerkUntil[p.identity_id || "ai"] = performance.now() / 1000 + 1.2;
        });
      } else if (event === "utterance_partial") {
        $("partialText").textContent = `${data.speaker || 'Room'}: ${data.text || ''}`;
        $("partialBanner").classList.add("visible");
      } else if (event === "utterance_final") {
        $("partialBanner").classList.remove("visible");
        if (state.roomState && data.utterance) {
          state.roomState.utterances.push(data.utterance);
          renderTranscript();
        }
      } else if (event === "ai_speaking") {
        const iid = data.identity_id || "ai";
        state.speaking[iid] = { ...data, startPerf: performance.now() / 1000 };
      } else if (event === "ai_stopped") {
        const iid = data.identity_id || "ai";
        delete state.speaking[iid];
      } else if (event === "queue_update" || event === "room_updated" || event === "capture_started" || event === "capture_stopped") {
        if (state.activeRoomId) loadRoom(state.activeRoomId, false);
      }
    }

    // ── Room Actions ──────────────────────────────────────────────────────
    async function loadAll() {
      const [roomsRes, devRes, idRes, docRes] = await Promise.all([
        api("/api/v1/rooms"),
        api("/api/v1/devices"),
        api("/api/v1/identities"),
        api("/api/v1/doctor"),
      ]);
      state.rooms = roomsRes.rooms || [];
      state.devices = devRes;
      state.identities = idRes.identities || [];
      state.doctor = docRes;
      renderRooms();
      renderIdentities();
      renderDoctor();
      if (!state.activeRoomId && state.rooms.length) {
        await selectRoom(state.rooms[0].room_id);
      }
      await refreshHostingAndLan();
    }

    async function selectRoom(roomId) {
      state.activeRoomId = roomId;
      renderRooms();
      await loadRoom(roomId, true);
    }

    async function loadRoom(roomId, reconnectSse = false) {
      state.roomState = await api(`/api/v1/rooms/${encodeURIComponent(roomId)}`);
      renderVideoStage();
      renderParticipants();
      renderControls();
      renderTranscript();
      renderQueue();
      if (reconnectSse) connectRoomSse(roomId);
    }

    async function patchControls(patch) {
      if (!state.activeRoomId) return;
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      await loadRoom(state.activeRoomId, false);
    }

    window.selectRoom = selectRoom;
    window.toggleHostingMode = toggleHostingMode;
    window.removeParticipant = async (pid) => {
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/participants/${encodeURIComponent(pid)}`, { method: "DELETE" });
      await loadRoom(state.activeRoomId, false);
    };
    window.promptRelabel = async (uid, cluster, curName) => {
      const newName = prompt(`Rename speaker (${cluster || 'turn'}):`, curName);
      if (!newName || !newName.trim()) return;
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/relabel`, {
        method: "POST",
        body: JSON.stringify(cluster ? { diar_cluster: cluster, new_name: newName.trim() } : { utterance_id: uid, new_name: newName.trim() }),
      });
      await loadRoom(state.activeRoomId, false);
    };
    window.approveQueue = async (itemId) => {
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/queue/${encodeURIComponent(itemId)}/approve`, { method: "POST", body: "{}" });
    };
    window.dismissQueue = async (itemId) => {
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/queue/${encodeURIComponent(itemId)}/dismiss`, { method: "POST", body: "{}" });
      await loadRoom(state.activeRoomId, false);
    };

    // ── Event Bindings ────────────────────────────────────────────────────
    $("btnNewRoom").onclick = async () => {
      const title = prompt("New Live Room Title:", "Multi-Person Sanctuary Room");
      if (!title) return;
      const res = await api("/api/v1/rooms", { method: "POST", body: JSON.stringify({ title }) });
      await loadAll();
      if (res.room && res.room.room_id) await selectRoom(res.room.room_id);
    };
    $("btnAddPart").onclick = async () => {
      const name = prompt("Participant display name (e.g. Alex):");
      if (!name) return;
      const role = prompt("Role (host / participant / moderator / supervisor):", "participant") || "participant";
      const mics = (state.devices.inputs || []).map(d => `${d.device_id}: ${d.name}`).join("\n");
      const micId = prompt(`Optional dedicated physical mic device ID (leave blank for shared diarized mic):\n${mics}`, "") || "";
      const micObj = (state.devices.inputs || []).find(d => String(d.device_id) === micId.trim());
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/participants`, {
        method: "POST",
        body: JSON.stringify({
          display_name: name.trim(),
          role: role.trim(),
          source_type: micObj ? "dedicated_mic" : "shared_mic",
          mic_device_id: micObj ? String(micObj.device_id) : "",
          mic_device_name: micObj ? micObj.name : "",
        }),
      });
      await loadRoom(state.activeRoomId, false);
    };
    $("btnSyncMeet").onclick = async () => {
      await api("/api/v1/identities/sync-meet", { method: "POST", body: "{}" });
      await loadAll();
    };
    $("btnCaptureToggle").onclick = async () => {
      if (!state.activeRoomId) return;
      if (state.roomState && state.roomState.capturing) {
        await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/capture/stop`, { method: "POST", body: "{}" });
      } else {
        showLoader("Warming NVIDIA Nemotron ASR + Diarization & Hardware AEC...");
        try {
          await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/capture/start`, { method: "POST", body: "{}" });
        } catch (err) {
          alert("Could not start capture: " + err.message);
        } finally {
          hideLoader();
        }
      }
      await loadRoom(state.activeRoomId, false);
    };
    $("btnBargeStop").onclick = () => api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/stop-speaking`, { method: "POST", body: "{}" });
    $("selAudioMode").onchange = (e) => patchControls({ audio_mode: e.target.value });
    $("selAiMode").onchange = (e) => patchControls({ ai_mode: e.target.value });
    $("selBrainMode").onchange = (e) => patchControls({ voice_brain_mode: e.target.value });
    $("btnAec").onclick = () => patchControls({ aec_enabled: !state.roomState.room.aec_enabled });
    $("btnRadio").onclick = () => patchControls({ radio_mode: !state.roomState.room.radio_mode });
    $("btnHostingMode").onclick = toggleHostingMode;
    $("btnRefreshDoctor").onclick = loadAll;
    $("btnExport").onclick = async () => {
      const res = await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/export`, { method: "POST", body: "{}" });
      alert(`Exported SHA-256 verified bundle:\n${res.bundle_dir}`);
    };
    async function sendTextMsg() {
      const text = $("msgInput").value.trim();
      if (!text || !state.activeRoomId) return;
      $("msgInput").value = "";
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/message`, {
        method: "POST",
        body: JSON.stringify({ text, speaker_name: $("msgSpeaker").value.trim() || "Host", speaker_role: "host" }),
      });
    }
    $("btnSendMsg").onclick = sendTextMsg;
    $("msgInput").addEventListener("keydown", (e) => { if (e.key === "Enter") sendTextMsg(); });
    $("btnAiSpeakPrompt").onclick = async () => {
      const text = $("msgInput").value.trim();
      if (!text || !state.activeRoomId) return;
      $("msgInput").value = "";
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/speak`, {
        method: "POST",
        body: JSON.stringify({ text, confirm_speak: true, dry_run: false }),
      });
    };

    // ── Origin-Guarded PWA Install Prompt ─────────────────────────────────
    const isCanonicalOrigin = window.location.protocol === "https:" && window.location.hostname.toLowerCase() === "roshi.livechat.local";
    if (isCanonicalOrigin && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
      window.addEventListener("beforeinstallprompt", (e) => {
        e.preventDefault();
        state.deferredPrompt = e;
        $("btnInstallApp").style.display = "inline-flex";
      });
      api("/api/v1/app/status").then(st => {
        if (!st.installed && !st.dismissed) {
          $("btnInstallApp").style.display = "inline-flex";
          $("installModal").classList.add("visible");
        }
      }).catch(() => {});
    }
    $("btnInstallApp").onclick = () => $("installModal").classList.add("visible");
    $("btnDismissInstall").onclick = async () => {
      $("installModal").classList.remove("visible");
      await api("/api/v1/app/dismiss-install", { method: "POST", body: "{}" }).catch(() => {});
    };
    $("btnConfirmInstall").onclick = async () => {
      $("installModal").classList.remove("visible");
      if (state.deferredPrompt) {
        state.deferredPrompt.prompt();
        state.deferredPrompt = null;
      }
      await api("/api/v1/app/install", { method: "POST", body: "{}" }).catch(() => {});
      $("btnInstallApp").style.display = "none";
    };

    initLayoutControls();
    loadAll();
    requestAnimationFrame(animateAvatars);
  </script>
</body>
</html>
"""

LAN_JOIN_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0" />
  <title>Join Roshi Live Chat Room</title>
  <style>
    body { margin:0; background:#08101c; color:#eef2ff; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; padding:14px; }
    .wrap { max-width:540px; margin:0 auto; display:flex; flex-direction:column; gap:12px; }
    .card { background:#101d33; border:1px solid rgba(212,168,83,0.28); border-radius:14px; padding:14px; display:flex; flex-direction:column; gap:10px; }
    h2 { margin:0; color:#d4a853; font-size:17px; }
    input, select, button { border-radius:10px; padding:10px 12px; font-size:15px; border:1px solid rgba(148,163,184,0.25); background:#0a1322; color:#eef2ff; }
    button { background:rgba(212,168,83,0.22); border-color:#d4a853; color:#fef3c7; font-weight:700; cursor:pointer; }
    button.recording { background:rgba(251,113,133,0.28); border-color:#fb7185; color:#ffe4e6; }
    #log { max-height:42vh; overflow-y:auto; display:flex; flex-direction:column; gap:8px; }
    .turn { background:#091220; border-left:3px solid #38bdf8; border-radius:8px; padding:8px 10px; font-size:14px; }
    .turn.ai { border-left-color:#d4a853; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h2>✦ Join Roshi Live Chat</h2>
      <div id="joinForm" style="display:flex;flex-direction:column;gap:8px;">
        <input id="nameIn" placeholder="Your name (e.g. Jordan)" />
        <select id="roleIn">
          <option value="participant">Participant</option>
          <option value="supervisor">Supervisor / Moderator</option>
          <option value="host">Host</option>
          <option value="observer">Observer</option>
        </select>
        <button id="btnJoin">Join Active Room</button>
      </div>
      <div id="liveControls" style="display:none;flex-direction:column;gap:8px;">
        <div id="roomTitle" style="font-size:13px;color:#38bdf8;font-weight:700;"></div>
        <button id="btnMic">🎙 Tap to Speak (Send Voice Turn)</button>
        <div style="display:flex;gap:6px;">
          <input id="txtIn" style="flex:1;" placeholder="Or type a message..." />
          <button id="btnTxt">Send</button>
        </div>
      </div>
    </div>
    <div class="card">
      <div style="font-size:12px;color:#d4a853;font-weight:700;text-transform:uppercase;">Live Room Transcript</div>
      <div id="log"></div>
    </div>
  </div>
  <audio id="remoteAiAudio" autoplay playsinline></audio>
  <script>
    let roomId = "", participantId = "", displayName = "", role = "participant";
    let recording = false, audioCtx = null, mediaStream = null, pcmChunks = [];

    function encodeWav16k(chunks, sampleRate) {
      const total = chunks.reduce((a, b) => a + b.length, 0);
      const merged = new Float32Array(total);
      let off = 0;
      for (const c of chunks) { merged.set(c, off); off += c.length; }
      const ratio = sampleRate / 16000;
      const outLen = Math.max(1, Math.floor(merged.length / ratio));
      const buf = new ArrayBuffer(44 + outLen * 2);
      const v = new DataView(buf);
      const ws = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
      ws(0, "RIFF"); v.setUint32(4, 36 + outLen * 2, true); ws(8, "WAVE");
      ws(12, "fmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
      v.setUint32(24, 16000, true); v.setUint32(28, 32000, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
      ws(36, "data"); v.setUint32(40, outLen * 2, true);
      for (let i = 0; i < outLen; i++) {
        const s = Math.max(-1, Math.min(1, merged[Math.min(merged.length - 1, Math.floor(i * ratio))]));
        v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
      }
      return new Blob([buf], { type: "audio/wav" });
    }

    function appendTurn(u) {
      const log = document.getElementById("log");
      const div = document.createElement("div");
      div.className = "turn " + (u.is_ai ? "ai" : "");
      div.innerHTML = `<strong>${u.speaker_name}</strong> <span style="opacity:.6;font-size:11px;">(${u.speaker_role})</span>: ${u.text}`;
      log.appendChild(div);
      log.scrollTop = log.scrollHeight;
    }

    document.getElementById("btnJoin").onclick = async () => {
      displayName = document.getElementById("nameIn").value.trim() || "LAN Guest";
      role = document.getElementById("roleIn").value;
      const rooms = await (await fetch("/api/v1/rooms")).json();
      roomId = rooms.rooms[0].room_id;
      const joined = await (await fetch(`/api/v1/rooms/${roomId}/lan-join`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ display_name: displayName, role }),
      })).json();
      participantId = joined.participant.participant_id;
      document.getElementById("roomTitle").textContent = `Connected to: ${rooms.rooms[0].title} as ${displayName}`;
      document.getElementById("joinForm").style.display = "none";
      document.getElementById("liveControls").style.display = "flex";
      const st = await (await fetch(`/api/v1/rooms/${roomId}`)).json();
      (st.utterances || []).slice(-30).forEach(appendTurn);
      const es = new EventSource(`/api/v1/rooms/${roomId}/events`);
      es.onmessage = (ev) => {
        const pkt = JSON.parse(ev.data);
        if (pkt.event === "utterance_final" && pkt.data.utterance) appendTurn(pkt.data.utterance);
        if (pkt.event === "ai_speaking" && pkt.data.audio_url) {
          const el = document.getElementById("remoteAiAudio");
          el.src = pkt.data.audio_url; el.play().catch(() => {});
        }
      };
    };

    document.getElementById("btnMic").onclick = async () => {
      const btn = document.getElementById("btnMic");
      if (!recording) {
        mediaStream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
        audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const src = audioCtx.createMediaStreamSource(mediaStream);
        const proc = audioCtx.createScriptProcessor(4096, 1, 1);
        pcmChunks = [];
        proc.onaudioprocess = (e) => { if (recording) pcmChunks.push(new Float32Array(e.inputBuffer.getChannelData(0))); };
        src.connect(proc); proc.connect(audioCtx.destination);
        recording = true;
        btn.textContent = "⏹ Tap to Finish & Send Turn";
        btn.classList.add("recording");
      } else {
        recording = false;
        btn.textContent = "⏳ Transcribing with Nemotron...";
        btn.classList.remove("recording");
        const sr = audioCtx ? audioCtx.sampleRate : 48000;
        if (mediaStream) mediaStream.getTracks().forEach(t => t.stop());
        if (audioCtx) audioCtx.close().catch(() => {});
        const wavBlob = encodeWav16k(pcmChunks, sr);
        const qs = new URLSearchParams({ participant_id: participantId, display_name: displayName, role });
        await fetch(`/api/v1/rooms/${roomId}/lan-audio?${qs}`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: wavBlob });
        btn.textContent = "🎙 Tap to Speak (Send Voice Turn)";
      }
    };

    document.getElementById("btnTxt").onclick = async () => {
      const inp = document.getElementById("txtIn");
      const text = inp.value.trim();
      if (!text) return;
      inp.value = "";
      await fetch(`/api/v1/rooms/${roomId}/message`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, speaker_name: displayName, speaker_role: role, participant_id: participantId }),
      });
    };
  </script>
</body>
</html>
"""
