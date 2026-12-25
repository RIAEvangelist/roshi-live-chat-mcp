"""Concept C — 'Zen Focus Conversational Sanctuary' Studio UI + Real 20-Pose LivePortrait 3D Neural Lip-Sync."""

from __future__ import annotations

STUDIO_HTML = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Roshi's Live Chat Studio</title>
  <link rel="icon" type="image/png" href="/assets/logo.png" />
  <link rel="manifest" href="/manifest.webmanifest" />
  <meta name="theme-color" content="#08101c" />
  <style>
    :root {
      --bg: #070e19;
      --bg2: #0c1627;
      --panel: rgba(16, 28, 48, 0.88);
      --glass: rgba(12, 22, 39, 0.78);
      --border: rgba(212, 168, 83, 0.28);
      --border-soft: rgba(148, 163, 184, 0.16);
      --gold: #d4a853;
      --gold-soft: rgba(212, 168, 83, 0.16);
      --cyan: #38bdf8;
      --cyan-soft: rgba(56, 189, 248, 0.16);
      --green: #34d399;
      --rose: #fb7185;
      --text: #eef4ff;
      --muted: #94a3b8;
      --right-w: 310px;
      --left-w: 280px;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0; padding: 0; height: 100%; width: 100%; overflow: hidden;
      background: radial-gradient(circle at 42% 18%, #12233f 0%, var(--bg) 62%);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      font-size: 13px;
    }
    .app-shell { display: flex; flex-direction: column; height: 100vh; width: 100vw; overflow: hidden; }

    /* ── Top Header (Concept C Clean Sanctuary Bar) ── */
    .topbar {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 8px 16px; background: rgba(7, 14, 25, 0.94);
      border-bottom: 1px solid var(--border-soft); flex-shrink: 0; min-height: 54px;
    }
    .top-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex-wrap: wrap; }
    .brand { display: flex; align-items: center; gap: 9px; font-weight: 800; font-size: 15px; color: var(--gold); white-space: nowrap; }
    .brand img { width: 30px; height: 30px; object-fit: contain; }
    .room-select {
      background: #0d1a2e; color: var(--text); border: 1px solid var(--border);
      border-radius: 10px; padding: 6px 10px; font-size: 13px; font-weight: 600; outline: none; max-width: 220px;
    }
    .status-pills { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
    .sp-pill {
      display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
      font-size: 11px; font-weight: 600; border: 1px solid var(--border-soft);
      background: rgba(255,255,255,0.04); color: var(--text); white-space: nowrap;
    }
    .sp-pill.green { border-color: rgba(52,211,153,0.4); background: rgba(52,211,153,0.12); color: #a7f3d0; }
    .sp-pill.cyan { border-color: rgba(56,189,248,0.4); background: rgba(56,189,248,0.12); color: #bae6fd; }
    .sp-pill.gold { border-color: rgba(212,168,83,0.45); background: rgba(212,168,83,0.14); color: #fef3c7; cursor: pointer; }
    .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--muted); display: inline-block; }
    .dot.ok { background: var(--green); box-shadow: 0 0 8px var(--green); }
    .dot.cyan { background: var(--cyan); box-shadow: 0 0 8px var(--cyan); }
    .dot.gold { background: var(--gold); box-shadow: 0 0 8px var(--gold); }
    .dot.live { background: var(--rose); box-shadow: 0 0 10px var(--rose); animation: pulse 1.2s infinite; }
    @keyframes pulse { 0%,100% { opacity:1; transform:scale(1); } 50% { opacity:0.45; transform:scale(1.25); } }

    .nav-btn.active { border-color: var(--cyan); background: var(--cyan-soft); color: #e0f2fe; }
    :focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; border-radius: 6px; }
    .skip-link {
      position: fixed; top: -120px; inset-inline-start: 14px; z-index: 999;
      background: #f3cc7a; color: #070e19; font-weight: 700; font-size: 13px;
      padding: 8px 14px; border-radius: 9px; text-decoration: none; box-shadow: 0 8px 24px rgba(0,0,0,0.5);
    }
    .skip-link:focus, .skip-link:focus-visible { top: 10px; }
    .sr-only {
      position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
      overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
    }
    .locale-select {
      background: #0d1a2e; color: var(--text); border: 1px solid var(--border);
      border-radius: 9px; padding: 5px 8px; font-size: 12px; cursor: pointer;
    }
    .top-right { display: flex; align-items: center; gap: 6px; flex-shrink: 0; flex-wrap: wrap; }

    /* ── Workspace Layout (Collapsible Left Drawer + Focused Center + Resizable Right Inspector) ── */
    .workspace { display: flex; flex: 1; min-height: 0; width: 100%; overflow: hidden; position: relative; }
    .rail {
      background: rgba(10, 18, 32, 0.92); display: flex; flex-direction: column; min-height: 0;
      overflow: hidden; flex-shrink: 0; transition: width 0.16s ease;
    }
    .rail-left { width: var(--left-w); border-right: 1px solid var(--border-soft); }
    .rail-right { width: var(--right-w); border-left: 1px solid var(--border-soft); }
    .rail.collapsed { width: 0 !important; border: none !important; overflow: hidden; }
    .splitter { width: 5px; cursor: col-resize; background: transparent; flex-shrink: 0; }
    .splitter:hover, .splitter.dragging { background: rgba(212, 168, 83, 0.45); }
    .splitter.hidden { display: none; }
    .rail-scroll { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 14px; }

    .card {
      background: var(--panel); border: 1px solid var(--border-soft); border-radius: 14px;
      padding: 12px; display: flex; flex-direction: column; gap: 10px;
    }
    .card-head {
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      font-size: 11px; text-transform: uppercase; letter-spacing: 0.9px; color: var(--gold); font-weight: 700;
    }

    /* ── Focused Center Stage (Concept C Sanctuary) ── */
    .center-stage {
      flex: 1; min-width: 0; min-height: 0; display: flex; flex-direction: column;
      align-items: center; overflow: hidden; padding: 14px 20px 14px; gap: 12px;
    }

    /* Anchored Multi-AI Video Stage (1 Hero Centered -> Responsive Grid for 2+ AIs!) */
    .stage-container {
      width: 100%; max-width: 820px; flex-shrink: 0;
      display: grid; gap: 12px; justify-items: center;
      grid-template-columns: 1fr;
    }
    .stage-container.multi-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); max-width: 960px; }
    .stage-container.multi-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); max-width: 1080px; }

    .hero-frame {
      position: relative; width: 100%; max-width: 680px; aspect-ratio: 4 / 3; max-height: 41vh;
      border-radius: 18px; overflow: hidden; background: #050a14;
      border: 1.5px solid rgba(212, 168, 83, 0.42);
      box-shadow: 0 18px 55px rgba(0, 0, 0, 0.55), 0 0 36px rgba(212, 168, 83, 0.14);
      transition: box-shadow 0.2s ease, border-color 0.2s ease;
    }
    .stage-container.multi-2 .hero-frame,
    .stage-container.multi-3 .hero-frame { max-width: 100%; max-height: 34vh; }
    .hero-frame.speaking {
      border-color: var(--gold);
      box-shadow: 0 18px 60px rgba(0, 0, 0, 0.6), 0 0 42px rgba(212, 168, 83, 0.42), 0 0 18px rgba(56, 189, 248, 0.24);
    }
    .hero-frame canvas { width: 100%; height: 100%; display: block; object-fit: cover; }

    .stage-top-badge {
      position: absolute; top: 10px; right: 12px;
      background: rgba(7, 14, 25, 0.78); backdrop-filter: blur(8px);
      border: 1px solid rgba(56, 189, 248, 0.35); border-radius: 999px;
      padding: 4px 10px; font-size: 11px; font-weight: 600; color: #bae6fd;
      display: flex; align-items: center; gap: 6px; pointer-events: none;
    }
    .caption-ribbon {
      position: absolute; left: 16px; right: 16px; bottom: 12px;
      background: rgba(7, 14, 25, 0.84); backdrop-filter: blur(10px);
      border: 1px solid rgba(212, 168, 83, 0.35); border-radius: 12px;
      padding: 8px 13px; display: flex; flex-direction: column; gap: 2px;
      box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }
    .caption-speaker { font-size: 11px; font-weight: 700; color: var(--gold); display: flex; align-items: center; justify-content: space-between; }
    .caption-text { font-size: 13px; color: #f8fafc; line-height: 1.38; max-height: 2.8em; overflow: hidden; }

    /* Rolling Conversation Feed */
    .feed-wrap {
      width: 100%; max-width: 820px; flex: 1; min-height: 0;
      display: flex; flex-direction: column; gap: 8px; overflow-y: auto; padding: 2px 4px;
    }
    .turn {
      background: rgba(13, 24, 42, 0.78); border: 1px solid var(--border-soft);
      border-left: 3px solid var(--cyan); border-radius: 12px;
      padding: 9px 13px; display: flex; flex-direction: column; gap: 4px;
    }
    .turn.ai { border-left-color: var(--gold); background: rgba(212, 168, 83, 0.08); }
    .turn-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 11px; }
    .turn-who { display: flex; align-items: center; gap: 7px; font-weight: 700; color: var(--text); }
    .chip { font-size: 10px; padding: 2px 7px; border-radius: 999px; background: rgba(255,255,255,0.08); color: var(--muted); font-weight: 600; }
    .chip.gold { background: rgba(212,168,83,0.18); color: #fde68a; }
    .chip.cyan { background: rgba(56,189,248,0.18); color: #bae6fd; }
    .turn-body { font-size: 13.5px; line-height: 1.48; color: #f1f5f9; }

    /* Bottom Floating Glass Command Dock (Concept C Signature — Single Crisp Row!) */
    .command-dock {
      width: 100%; max-width: 980px; flex-shrink: 0;
      background: rgba(12, 22, 39, 0.92); backdrop-filter: blur(14px);
      border: 1px solid var(--border); border-radius: 16px;
      padding: 7px 10px; display: flex; align-items: center; gap: 7px; flex-wrap: nowrap;
      box-shadow: 0 12px 36px rgba(0, 0, 0, 0.45); position: relative;
    }
    @media (max-width: 940px) { .command-dock { flex-wrap: wrap; } }
    .go-live-btn {
      display: inline-flex; align-items: center; gap: 7px; padding: 8px 14px; border-radius: 999px;
      border: 1.5px solid var(--gold);
      background: linear-gradient(135deg, rgba(56, 189, 248, 0.28), rgba(212, 168, 83, 0.34));
      color: #fffbeb; font-weight: 800; font-size: 12.5px; cursor: pointer;
      box-shadow: 0 0 18px rgba(56, 189, 248, 0.25); transition: all 0.16s ease; white-space: nowrap; flex-shrink: 0;
    }
    .go-live-btn:hover { transform: translateY(-1px); box-shadow: 0 0 24px rgba(212, 168, 83, 0.45); }
    .go-live-btn.live {
      border-color: var(--rose); background: linear-gradient(135deg, rgba(251, 113, 133, 0.34), rgba(212, 168, 83, 0.28));
      box-shadow: 0 0 24px rgba(251, 113, 133, 0.42);
    }
    .dock-btn {
      display: inline-flex; align-items: center; gap: 5px; padding: 7px 10px; border-radius: 10px;
      border: 1px solid var(--border-soft); background: rgba(255,255,255,0.04); color: var(--text);
      font-size: 12px; font-weight: 600; cursor: pointer; white-space: nowrap; flex-shrink: 0; transition: all 0.15s ease;
    }
    .dock-btn:hover { border-color: var(--cyan); background: var(--cyan-soft); }
    .dock-btn.danger { border-color: rgba(251,113,133,0.45); background: rgba(251,113,133,0.14); color: #fecdd3; }
    .dock-btn.danger:hover { background: rgba(251,113,133,0.28); }
    .dock-input {
      flex: 1; min-width: 110px; background: #070f1d; color: var(--text);
      border: 1px solid var(--border-soft); border-radius: 10px; padding: 7px 10px; font-size: 12.5px; outline: none;
    }
    .dock-input:focus { border-color: var(--cyan); }
    .send-btn {
      width: 34px; height: 34px; border-radius: 10px; border: 1px solid var(--gold); flex-shrink: 0;
      background: linear-gradient(135deg, #d4a853, #b58732); color: #08101c;
      font-weight: 900; font-size: 15px; cursor: pointer; display: inline-flex; align-items: center; justify-content: center;
    }

    /* Popover Panels (Mode & Volume) */
    .popover {
      display: none; position: absolute; bottom: calc(100% + 10px); left: 12px; z-index: 50;
      width: min(360px, 92vw); background: #0d1a2e; border: 1px solid var(--gold);
      border-radius: 14px; padding: 14px; box-shadow: 0 18px 50px rgba(0,0,0,0.65);
      flex-direction: column; gap: 10px;
    }
    .popover.open { display: flex; }
    .pop-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; }
    .pop-row select, .pop-row input[type=range] { background: #070e19; color: var(--text); border: 1px solid var(--border-soft); border-radius: 8px; padding: 5px 8px; }

    /* Right Inspector Speaker Cards + VU Bars */
    .speaker-card {
      background: rgba(8, 16, 28, 0.72); border: 1px solid var(--border-soft); border-radius: 12px;
      padding: 10px 11px; display: flex; flex-direction: column; gap: 6px;
    }
    .speaker-card.ai { border-color: rgba(212, 168, 83, 0.36); background: rgba(212, 168, 83, 0.07); }
    .speaker-card.active { border-color: var(--cyan); box-shadow: 0 0 14px rgba(56, 189, 248, 0.2); }
    .vu-track { height: 5px; width: 100%; background: rgba(255,255,255,0.08); border-radius: 999px; overflow: hidden; }
    .vu-fill { height: 100%; width: 6%; background: linear-gradient(90deg, var(--cyan), var(--green), var(--gold)); transition: width 0.08s linear; }

    .btn-sm {
      padding: 4px 9px; border-radius: 8px; font-size: 11px; font-weight: 600; cursor: pointer;
      border: 1px solid var(--border-soft); background: rgba(255,255,255,0.05); color: var(--text); white-space: nowrap;
    }
    .btn-sm:hover { border-color: var(--gold); background: var(--gold-soft); }
    .btn-sm.gold { border-color: var(--gold); background: var(--gold-soft); color: #fef3c7; }

    .qr-box {
      background: #ffffff; padding: 10px; border-radius: 12px; width: 170px; height: 170px;
      margin: 4px auto; display: flex; align-items: center; justify-content: center;
    }
    .qr-box svg { width: 100%; height: 100%; }

    /* Zen Mokugyo Loader */
    .mokugyo-loader {
      display: none; position: fixed; inset: 0; background: rgba(7, 14, 25, 0.8); backdrop-filter: blur(6px);
      z-index: 90; align-items: center; justify-content: center; flex-direction: column; gap: 14px;
    }
    .mokugyo-loader.visible { display: flex; }
    .mokugyo-stage { position: relative; width: 120px; height: 110px; }
    .mokugyo-body { position: absolute; bottom: 0; left: 10px; width: 100px; animation: mokuPulse 1.1s ease-in-out infinite; }
    .mokugyo-mallet { position: absolute; top: 0; right: 2px; width: 74px; transform-origin: 85% 75%; animation: malletTap 1.1s ease-in-out infinite; }
    @keyframes malletTap { 0%,100% { transform: rotate(-22deg); } 45% { transform: rotate(8deg); } }
    @keyframes mokuPulse { 0%,40%,100% { transform: scale(1); } 50% { transform: scale(1.04); filter: drop-shadow(0 0 12px rgba(212,168,83,0.65)); } }

    /* Theater & Immersive Fullscreen */
    body.theater .rail, body.theater .splitter { display: none !important; }
    body.theater .hero-frame { max-height: 54vh; max-width: 780px; }
    body.immersive .topbar { display: none !important; }
    body.immersive .rail, body.immersive .splitter { display: none !important; }
    body.immersive .hero-frame { max-height: 58vh; max-width: 820px; }
    .exit-immersive { display: none; position: fixed; top: 12px; right: 16px; z-index: 95; }
    body.immersive .exit-immersive { display: inline-flex; }

    /* Slide-Over Settings & Queue Drawer */
    .drawer-backdrop { display: none; position: fixed; inset: 0; background: rgba(4,9,18,0.55); z-index: 70; justify-content: flex-end; }
    .drawer-backdrop.open { display: flex; }
    .drawer-panel {
      width: min(390px, 94vw); height: 100%; background: #0c172a; border-left: 1px solid var(--gold);
      padding: 16px; overflow-y: auto; display: flex; flex-direction: column; gap: 14px;
    }

    /* Origin-Guarded PWA Install Modal */
    .modal-backdrop { display: none; position: fixed; inset: 0; background: rgba(4,9,18,0.72); z-index: 85; align-items: center; justify-content: center; }
    .modal-backdrop.visible { display: flex; }
    .modal-card { width: min(430px, 92vw); background: #101d33; border: 1px solid var(--gold); border-radius: 16px; padding: 18px; display: flex; flex-direction: column; gap: 12px; }
    @media (max-width: 900px) {
      html, body { height: auto; min-height: 100%; overflow-x: hidden; overflow-y: auto; }
      .app-shell { height: auto; min-height: 100vh; width: 100%; overflow: visible; }
      .topbar { flex-wrap: wrap; padding: 8px 12px; }
      .top-right { width: 100%; }
      .workspace { flex-direction: column; overflow: visible; }
      .rail-left, .rail-right {
        width: 100% !important; border: none; border-bottom: 1px solid var(--border-soft); max-height: 400px;
      }
      .rail.collapsed { display: none !important; }
      .splitter { display: none !important; }
      .center-stage { overflow: visible; padding: 12px; }
      .stage-container.multi-2, .stage-container.multi-3 { grid-template-columns: 1fr; }
      .command-dock { flex-wrap: wrap; width: 100%; }
      .dock-input { min-width: 160px; flex: 1; }
    }
    @media (prefers-reduced-motion: reduce) {
      .mokugyo-body, .mokugyo-mallet, .dot.live { animation: none !important; }
      * { transition: none !important; }
    }
  </style>
</head>
<body>
  <a class="skip-link" href="#main-stage" data-i18n="skip">Skip to main live studio</a>
  <div id="studioLiveStatus" class="sr-only" aria-live="polite" aria-atomic="true"></div>
  <div class="app-shell">
    <!-- CLEAN CONCEPT C TOP HEADER -->
    <header class="topbar" role="banner">
      <div class="top-left">
        <div class="brand"><img src="/assets/logo.png" alt="" aria-hidden="true" /><span data-i18n="brand.title">Roshi Live Chat</span></div>
        <label for="selRoom" class="sr-only">Active live room</label>
        <select class="room-select" id="selRoom" title="Switch active live room"></select>
        <div class="status-pills">
          <span class="sp-pill green" id="pillNemo"><span class="dot ok" aria-hidden="true"></span>Nemotron Ready</span>
          <span class="sp-pill cyan" id="pillLipsync"><span class="dot cyan" aria-hidden="true"></span>LivePortrait 3D · Auto</span>
          <button type="button" class="sp-pill gold" id="pillHosting" title="Click to toggle Local Only / Intranet LAN QR"><span class="dot gold" id="hostingDot" aria-hidden="true"></span><span id="hostingLabel">LOCAL ONLY</span></button>
        </div>
      </div>
      <div class="top-right">
        <button type="button" class="nav-btn" id="btnRoomsDrawer" aria-expanded="false" aria-controls="leftRail" title="Toggle Rooms & AI Identities Drawer" data-i18n="btn.rooms">☰ Rooms</button>
        <button type="button" class="nav-btn" id="btnSettingsDrawer" aria-expanded="false" aria-controls="settingsDrawer" title="Open Whisper Queue, Presence & Hardware Drawer"><span data-i18n="btn.settings">⚙ Settings & Queue</span> <span class="chip gold" id="hdrQueueBadge" style="display:none;">0</span></button>
        <button type="button" class="nav-btn" id="btnTheater" aria-pressed="false" title="Theater Mode (T)" data-i18n="btn.theater">🎬 Theater</button>
        <button type="button" class="nav-btn" id="btnFullscreen" aria-pressed="false" title="Immersive Fullscreen (F)" data-i18n="btn.fullscreen">⛶ Fullscreen</button>
        <button type="button" class="nav-btn" id="btnInstallApp" style="display:none;border-color:var(--gold);color:#fef3c7;" data-i18n="btn.install">⬇ Install</button>
        <select id="studioLocaleSelect" class="locale-select" aria-label="Language"></select>
      </div>
    </header>

    <div class="workspace">
      <!-- COLLAPSIBLE LEFT ROOMS & IDENTITIES DRAWER (Collapsed by default in Concept C for Zen Focus!) -->
      <aside class="rail rail-left collapsed" id="leftRail" aria-label="Rooms and AI identities" aria-hidden="true">
        <div class="rail-scroll">
          <div class="card">
            <div class="card-head"><span data-i18n="hdr.liveRooms">Live Rooms</span><button type="button" class="btn-sm gold" id="btnNewRoom">+ New</button></div>
            <div id="roomsList" style="display:flex;flex-direction:column;gap:6px;"></div>
          </div>
          <div class="card">
            <div class="card-head"><span data-i18n="hdr.aiIds">AI Identities</span><button type="button" class="btn-sm" id="btnSyncMeet">Sync Meet</button></div>
            <div id="identitiesList" style="display:flex;flex-direction:column;gap:6px;"></div>
          </div>
        </div>
      </aside>
      <div class="splitter hidden" id="leftSplitter" role="separator" aria-orientation="vertical" aria-label="Resize rooms drawer" tabindex="0" title="Drag to resize · Double-click to reset"></div>

      <!-- FOCUSED CENTER SANCTUARY STAGE -->
      <main class="center-stage" id="main-stage" tabindex="-1" aria-label="Live conversation stage">
        <h1 class="sr-only" data-i18n="brand.title">Roshi Live Chat Studio</h1>
        <section class="stage-container" id="videoStage" aria-label="AI video stage"></section>
        <section class="feed-wrap" id="transcriptList" aria-label="Live room transcript" aria-live="polite"></section>

        <!-- FLOATING GLASS COMMAND DOCK -->
        <section class="command-dock" aria-label="Room controls and message composer">
          <button type="button" class="go-live-btn" id="btnCaptureToggle" data-i18n="btn.goLive">🎙 Go Live</button>
          <button type="button" class="dock-btn danger" id="btnBargeStop" title="Stop active AI speech immediately" data-i18n="btn.interrupt">⏹ Interrupt AI</button>
          <button type="button" class="dock-btn" id="btnRepeat" title="Repeat AI's last spoken reply (or say 'repeat' across the room!)" data-i18n="btn.repeat">↻ Repeat</button>
          <button type="button" class="dock-btn" id="btnModePop" aria-expanded="false" aria-controls="popMode">Hybrid · Full-Duplex ▾</button>
          <button type="button" class="dock-btn" id="btnVolPop" aria-expanded="false" aria-controls="popVol">🔊 Vol</button>
          <button type="button" class="dock-btn" id="btnPresenceCheck" title="Check camera presence & distance" data-i18n="btn.presence">📷 Presence</button>
          <label for="msgInput" class="sr-only">Message to room</label>
          <input class="dock-input" id="msgInput" data-i18n-placeholder="dock.msgPh" placeholder="Type a message or speak freely... (Enter to send)" />
          <button type="button" class="send-btn" id="btnSendMsg" aria-label="Send message" title="Send message">➤</button>

          <!-- Mode Popover -->
          <div class="popover" id="popMode" role="region" aria-label="Room and AI mode options">
            <div class="card-head"><span>Room & AI Controls</span><button type="button" class="btn-sm" aria-label="Close room controls" onclick="closePopovers()">✕</button></div>
            <div class="pop-row">
              <label for="selAudioMode">Room Audio</label>
              <select id="selAudioMode">
                <option value="hybrid">Hybrid (AEC + Mics + LAN)</option>
                <option value="shared_mic_diarized">Shared Mic + Diarization</option>
                <option value="multi_mic_per_person">Multi-Mic Per Person</option>
              </select>
            </div>
            <div class="pop-row">
              <label for="selAiMode">AI Mode</label>
              <select id="selAiMode">
                <option value="live_conversational">Full-Duplex Live</option>
                <option value="wake_word_or_direct">Wake-Word / Direct</option>
                <option value="whisper_approval">Whisper Approval</option>
                <option value="listen_and_transcribe">Scribe Only (Silent)</option>
              </select>
            </div>
            <div class="pop-row">
              <label for="selBrainMode">Voice Brain</label>
              <select id="selBrainMode">
                <option value="both">Both (Local iGPU + MCP)</option>
                <option value="local_brain">Local iGPU / Model Manager</option>
                <option value="mcp_agent_only">MCP / Agent Board Only</option>
                <option value="off">Off</option>
              </select>
            </div>
            <div class="pop-row">
              <button type="button" class="btn-sm" id="btnAec">Hardware AEC: ON</button>
              <button type="button" class="btn-sm" id="btnRadio">Radio 10s Pause: OFF</button>
            </div>
            <div class="pop-row" style="border-top:1px solid var(--border-soft);padding-top:8px;">
              <label for="msgSpeaker" class="sr-only">Your display name</label>
              <input id="msgSpeaker" style="width:120px;background:#070e19;color:var(--text);border:1px solid var(--border-soft);border-radius:8px;padding:4px 8px;" value="Host" placeholder="Your name" />
              <button type="button" class="btn-sm gold" id="btnSpeakAsAi">Test AI Lip-Sync</button>
            </div>
          </div>

          <!-- Volume Popover -->
          <div class="popover" id="popVol" role="region" aria-label="System and AI volume controls" style="left:auto;inset-inline-end:12px;">
            <div class="card-head"><span>System & AI Volume</span><button type="button" class="btn-sm" aria-label="Close volume controls" onclick="closePopovers()">✕</button></div>
            <div class="pop-row">
              <label for="rngSysVol">Laptop Speakers</label>
              <span id="lblSysVol" style="color:var(--gold);font-weight:700;">--%</span>
            </div>
            <input type="range" id="rngSysVol" min="0" max="100" value="70" style="width:100%;" />
            <div class="pop-row">
              <label for="rngAiVol">AI Voice Gain</label>
              <span id="lblAiVol" style="color:var(--cyan);font-weight:700;">100%</span>
            </div>
            <input type="range" id="rngAiVol" min="30" max="180" value="100" style="width:100%;" />
            <div style="font-size:11px;color:var(--muted);">Voice shortcuts work across the room: say <strong>"repeat"</strong>, <strong>"louder"</strong>, or <strong>"quieter"</strong> anytime.</div>
          </div>
        </section>
      </main>

      <!-- SLIM RESIZABLE RIGHT INSPECTOR (Active Speakers & Mics + LAN QR Join) -->
      <div class="splitter" id="rightSplitter" role="separator" aria-orientation="vertical" aria-label="Resize inspector rail" tabindex="0" title="Drag to resize · Double-click to reset"></div>
      <aside class="rail rail-right" id="rightRail" aria-label="Active speakers and LAN join">
        <div class="rail-scroll">
          <div class="card">
            <div class="card-head">
              <span data-i18n="hdr.speakers">Active Speakers & Mics</span>
              <button type="button" class="btn-sm" id="btnAddPart">+ Add</button>
            </div>
            <div id="participantsList" style="display:flex;flex-direction:column;gap:8px;"></div>
          </div>

          <div class="card">
            <div class="card-head">
              <span data-i18n="hdr.lanJoin">LAN Multi-Device Join</span>
              <span class="chip" id="lanBadge">OFF</span>
            </div>
            <div id="lanShareArea" style="display:flex;flex-direction:column;gap:8px;"></div>
          </div>
        </div>
      </aside>
    </div>
  </div>

  <!-- SLIDE-OVER SETTINGS, WHISPER QUEUE & HARDWARE DRAWER -->
  <div class="drawer-backdrop" id="settingsDrawer" role="dialog" aria-modal="true" aria-labelledby="settingsDrawerTitle" aria-hidden="true" onclick="if(event.target===this)closeSettingsDrawer()">
    <div class="drawer-panel">
      <div class="card-head" style="font-size:13px;"><span id="settingsDrawerTitle">Studio Settings, Queue & Hardware</span><button type="button" class="btn-sm" id="btnCloseSettingsDrawer" onclick="closeSettingsDrawer()">✕ Close</button></div>

      <div class="card">
        <div class="card-head"><span>Whisper Approval Queue</span><span class="chip gold" id="queueCount">0</span></div>
        <div id="queueList" style="display:flex;flex-direction:column;gap:8px;"></div>
      </div>

      <div class="card">
        <div class="card-head"><span>Desktop Attention Toast & Presence</span></div>
        <div id="presenceBox" style="font-size:12px;color:var(--muted);">Click 📷 Presence in the dock to check camera presence & distance.</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button type="button" class="btn-sm gold" id="btnTestToast">🔔 Test Desktop Toast</button>
          <button type="button" class="btn-sm" id="btnExport">Export SHA-256 Bundle</button>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><span>Adaptive Hardware & Telemetry</span><button type="button" class="btn-sm" id="btnRefreshDoctor">Refresh</button></div>
        <div id="doctorBox" style="display:flex;flex-direction:column;gap:6px;font-size:12px;color:var(--muted);"></div>
      </div>
    </div>
  </div>

  <button type="button" class="nav-btn exit-immersive" id="btnExitImmersive" style="border-color:var(--gold);background:rgba(8,16,28,0.9);">✕ Exit Fullscreen (Esc)</button>

  <div class="mokugyo-loader" id="mokugyoLoader" role="status" aria-live="polite" aria-hidden="true">
    <div class="mokugyo-stage">
      <img class="mokugyo-body" src="/assets/mokugyo.png" alt="" />
      <img class="mokugyo-mallet" src="/assets/mokugyo-mallet.png" alt="" />
    </div>
    <div id="loaderLabel" style="color:var(--gold);font-weight:700;letter-spacing:0.3px;">Warming NVIDIA Nemotron Streaming Engine...</div>
  </div>

  <div class="modal-backdrop" id="installModal" role="dialog" aria-modal="true" aria-labelledby="installModalTitle" aria-hidden="true">
    <div class="modal-card">
      <div style="display:flex;align-items:center;gap:10px;">
        <img src="/assets/logo.png" alt="" aria-hidden="true" style="width:42px;height:42px;object-fit:contain;" />
        <div>
          <div id="installModalTitle" style="font-size:15px;font-weight:700;color:var(--gold);">Install Roshi's Live Chat Studio</div>
          <div style="font-size:12px;color:var(--muted);">Launch as a native desktop app on https://roshi.livechat.local/</div>
        </div>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;">
        <button type="button" class="btn-sm" id="btnDismissInstall">Not now</button>
        <button type="button" class="btn-sm gold" id="btnConfirmInstall">Install Desktop App</button>
      </div>
    </div>
  </div>

  <script>
    const LC_STORAGE_KEY = "roshi_live_chat_studio_locale";
    const LC_SUPPORTED_LOCALES = ["en", "es", "zh", "hi", "ar", "pt", "fr", "ja", "de", "ko"];
    const LC_LOCALE_LABELS = {
      en: "English", es: "Español", zh: "中文", hi: "हिन्दी", ar: "العربية",
      pt: "Português", fr: "Français", ja: "日本語", de: "Deutsch", ko: "한국어",
    };
    const LC_I18N = {
      en: {
        "skip": "Skip to main live studio", "brand.title": "Roshi Live Chat",
        "btn.rooms": "☰ Rooms", "btn.settings": "⚙ Settings & Queue",
        "btn.theater": "🎬 Theater", "btn.fullscreen": "⛶ Fullscreen", "btn.install": "⬇ Install",
        "hdr.liveRooms": "Live Rooms", "hdr.aiIds": "AI Identities",
        "hdr.speakers": "Active Speakers & Mics", "hdr.lanJoin": "LAN Multi-Device Join",
        "btn.goLive": "🎙 Go Live", "btn.interrupt": "⏹ Interrupt AI",
        "btn.repeat": "↻ Repeat", "btn.presence": "📷 Presence",
        "dock.msgPh": "Type a message or speak freely... (Enter to send)",
      },
      es: {
        "skip": "Saltar al estudio en vivo principal", "brand.title": "Roshi Live Chat",
        "btn.rooms": "☰ Salas", "btn.settings": "⚙ Ajustes y Cola",
        "btn.theater": "🎬 Teatro", "btn.fullscreen": "⛶ Pantalla completa",
        "hdr.liveRooms": "Salas activas", "hdr.aiIds": "Identidades IA",
        "hdr.speakers": "Hablantes y micrófonos", "hdr.lanJoin": "Unión LAN multidispositivo",
        "btn.goLive": "🎙 En vivo", "btn.interrupt": "⏹ Interrumpir IA",
        "btn.repeat": "↻ Repetir", "btn.presence": "📷 Presencia",
        "dock.msgPh": "Escribe un mensaje o habla libremente...",
      },
      zh: {
        "skip": "跳到实时工作室主区", "brand.title": "Roshi 实时对话",
        "btn.rooms": "☰ 房间", "btn.settings": "⚙ 设置与队列",
        "btn.theater": "🎬 剧场", "btn.fullscreen": "⛶ 全屏",
        "hdr.liveRooms": "实时房间", "hdr.aiIds": "AI 身份",
        "hdr.speakers": "当前说话人与麦克风", "hdr.lanJoin": "局域网多设备加入",
        "btn.goLive": "🎙 开始直播", "btn.interrupt": "⏹ 打断 AI",
        "btn.repeat": "↻ 重复", "btn.presence": "📷 在场检测",
        "dock.msgPh": "输入消息或直接说话…（回车发送）",
      },
      hi: {
        "skip": "मुख्य लाइव स्टूडियो पर जाएँ", "brand.title": "रोशी लाइव चैट",
        "btn.rooms": "☰ रूम", "btn.settings": "⚙ सेटिंग्स",
        "btn.theater": "🎬 थिएटर", "btn.fullscreen": "⛶ फ़ुलस्क्रीन",
        "btn.goLive": "🎙 लाइव शुरू करें", "dock.msgPh": "संदेश लिखें या बोलें…",
      },
      ar: {
        "skip": "الانتقال إلى استوديو البث المباشر الرئيسي", "brand.title": "دردشة روشي المباشرة",
        "btn.rooms": "☰ الغرف", "btn.settings": "⚙ الإعدادات والقائمة",
        "btn.theater": "🎬 المسرح", "btn.fullscreen": "⛶ ملء الشاشة",
        "hdr.liveRooms": "الغرف النشطة", "hdr.aiIds": "هويات الذكاء الاصطناعي",
        "hdr.speakers": "المتحدثون والميكروفونات", "hdr.lanJoin": "انضمام LAN عبر الأجهزة",
        "btn.goLive": "🎙 بدء البث", "btn.interrupt": "⏹ مقاطعة الذكاء الاصطناعي",
        "btn.repeat": "↻ تكرار", "btn.presence": "📷 الحضور",
        "dock.msgPh": "اكتب رسالة أو تحدث بحرية...",
      },
      pt: {
        "skip": "Pular para o estúdio ao vivo", "brand.title": "Roshi Live Chat",
        "btn.rooms": "☰ Salas", "btn.settings": "⚙ Ajustes e Fila",
        "btn.theater": "🎬 Teatro", "btn.fullscreen": "⛶ Tela cheia",
        "btn.goLive": "🎙 Ao Vivo", "dock.msgPh": "Digite uma mensagem ou fale...",
      },
      fr: {
        "skip": "Aller au studio en direct", "brand.title": "Roshi Live Chat",
        "btn.rooms": "☰ Salles", "btn.settings": "⚙ Réglages & File",
        "btn.theater": "🎬 Théâtre", "btn.fullscreen": "⛶ Plein écran",
        "btn.goLive": "🎙 En direct", "dock.msgPh": "Tapez un message ou parlez...",
      },
      ja: {
        "skip": "ライブスタジオ本体へスキップ", "brand.title": "Roshi Live Chat",
        "btn.rooms": "☰ ルーム", "btn.settings": "⚙ 設定とキュー",
        "btn.theater": "🎬 シアター", "btn.fullscreen": "⛶ 全画面",
        "btn.goLive": "🎙 開始", "dock.msgPh": "メッセージを入力または話しかける…",
      },
      de: {
        "skip": "Zum Live-Studio-Bereich springen", "brand.title": "Roshi Live Chat",
        "btn.rooms": "☰ Räume", "btn.settings": "⚙ Einstellungen",
        "btn.theater": "🎬 Theater", "btn.fullscreen": "⛶ Vollbild",
        "btn.goLive": "🎙 Live gehen", "dock.msgPh": "Nachricht eingeben oder sprechen...",
      },
      ko: {
        "skip": "라이브 스튜디오 본문으로 건너뛰기", "brand.title": "Roshi 라이브 챗",
        "btn.rooms": "☰ 방", "btn.settings": "⚙ 설정 및 대기열",
        "btn.theater": "🎬 극장", "btn.fullscreen": "⛶ 전체 화면",
        "btn.goLive": "🎙 라이브 시작", "dock.msgPh": "메시지를 입력하거나 말하세요...",
      },
    };
    function normLcTag(t) {
      if (!t || typeof t !== "string") return "";
      const c = t.trim().replace(/_/g, "-");
      if (!c) return "";
      try {
        if (typeof Intl !== "undefined" && typeof Intl.Locale === "function") {
          const l = new Intl.Locale(c);
          const m = typeof l.maximize === "function" ? l.maximize() : l;
          const b = (m.language || l.language || "").toLowerCase();
          if (LC_SUPPORTED_LOCALES.includes(b)) return b;
        }
      } catch {}
      const p = c.toLowerCase().split("-")[0];
      return LC_SUPPORTED_LOCALES.includes(p) ? p : "";
    }
    function resolveLcLocale() {
      try {
        const q = normLcTag(new URLSearchParams(window.location.search || "").get("lang") || "");
        if (q) { try { localStorage.setItem(LC_STORAGE_KEY, q); } catch {} return q; }
      } catch {}
      try {
        const s = normLcTag(localStorage.getItem(LC_STORAGE_KEY) || "");
        if (s) return s;
      } catch {}
      const navs = [].concat(navigator.languages || [], navigator.language || []);
      for (const c of navs) {
        const m = normLcTag(c);
        if (m) return m;
      }
      return "en";
    }
    function applyLcLocale(loc, persist) {
      const code = LC_SUPPORTED_LOCALES.includes(loc) ? loc : "en";
      const d = LC_I18N[code] || LC_I18N.en;
      const fb = LC_I18N.en;
      document.documentElement.lang = code;
      document.documentElement.dir = code === "ar" ? "rtl" : "ltr";
      document.querySelectorAll("[data-i18n]").forEach(el => {
        const k = el.getAttribute("data-i18n");
        const v = d[k] || fb[k];
        if (v) el.textContent = v;
      });
      document.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
        const k = el.getAttribute("data-i18n-placeholder");
        const v = d[k] || fb[k];
        if (v) el.setAttribute("placeholder", v);
      });
      const sel = document.getElementById("studioLocaleSelect");
      if (sel && sel.value !== code) sel.value = code;
      if (persist) {
        try { localStorage.setItem(LC_STORAGE_KEY, code); } catch {}
        const live = document.getElementById("studioLiveStatus");
        if (live) live.textContent = LC_LOCALE_LABELS[code] || code;
      }
    }
    function initLcI18n() {
      const sel = document.getElementById("studioLocaleSelect");
      if (sel && !sel.options.length) {
        for (const c of LC_SUPPORTED_LOCALES) {
          const o = document.createElement("option");
          o.value = c;
          o.textContent = LC_LOCALE_LABELS[c] || c;
          sel.appendChild(o);
        }
        sel.addEventListener("change", (ev) => applyLcLocale(ev.target.value, true));
      }
      applyLcLocale(resolveLcLocale(), false);
    }
    let _drawerOpener = null;
    window.closeSettingsDrawer = () => {
      const dr = document.getElementById("settingsDrawer");
      if (!dr) return;
      dr.classList.remove("open");
      dr.setAttribute("aria-hidden", "true");
      document.getElementById("btnSettingsDrawer").setAttribute("aria-expanded", "false");
      if (_drawerOpener && typeof _drawerOpener.focus === "function") _drawerOpener.focus();
      _drawerOpener = null;
    };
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
      rigs: {},          // iid -> { ready, meta, images, idleFrom, idleTo, idleStartMs, idleDurMs, nextIdleMs, pathQueue, blinkStartMs, nextBlinkMs, earKey, earStartMs, earDurMs, nextEarMs, curVis, prevVis, visMix, maskCanvas, maskCtx }
      avatarImages: {},
      micDbByChannel: {},
      captionSpeaker: "",
      captionText: "Ready — click Go Live or type below to start talking.",
      deferredPrompt: null,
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

    function showLoader(msg) { $("loaderLabel").textContent = msg || "Loading..."; const l = $("mokugyoLoader"); l.classList.add("visible"); l.setAttribute("aria-hidden", "false"); }
    function hideLoader() { const l = $("mokugyoLoader"); l.classList.remove("visible"); l.setAttribute("aria-hidden", "true"); }
    window.closePopovers = () => {
      $("popMode").classList.remove("open"); $("popVol").classList.remove("open");
      $("btnModePop").setAttribute("aria-expanded", "false");
      $("btnVolPop").setAttribute("aria-expanded", "false");
    };

    // ── Layout Controls (Resizable Splitters + Collapsible Rails + Theater T + Fullscreen F) ──
    function initLayoutControls() {
      const leftRail = $("leftRail"), rightRail = $("rightRail");
      const leftSplit = $("leftSplitter"), rightSplit = $("rightSplitter");
      const savedL = localStorage.getItem("rlc_c_left_w");
      const savedR = localStorage.getItem("rlc_c_right_w");
      if (savedL) document.documentElement.style.setProperty("--left-w", savedL + "px");
      if (savedR) document.documentElement.style.setProperty("--right-w", savedR + "px");

      function bindSplitter(splitter, varName, key, isRight) {
        let drag = false;
        splitter.addEventListener("mousedown", (e) => { drag = true; splitter.classList.add("dragging"); e.preventDefault(); });
        window.addEventListener("mousemove", (e) => {
          if (!drag) return;
          const w = isRight ? Math.max(240, Math.min(480, window.innerWidth - e.clientX)) : Math.max(220, Math.min(420, e.clientX));
          document.documentElement.style.setProperty(varName, w + "px");
          localStorage.setItem(key, String(Math.round(w)));
        });
        window.addEventListener("mouseup", () => { drag = false; splitter.classList.remove("dragging"); });
        splitter.addEventListener("dblclick", () => {
          const def = isRight ? 310 : 280;
          document.documentElement.style.setProperty(varName, def + "px");
          localStorage.setItem(key, String(def));
        });
      }
      bindSplitter(leftSplit, "--left-w", "rlc_c_left_w", false);
      bindSplitter(rightSplit, "--right-w", "rlc_c_right_w", true);

      $("btnRoomsDrawer").onclick = () => {
        const collapsed = leftRail.classList.toggle("collapsed");
        leftRail.setAttribute("aria-hidden", collapsed ? "true" : "false");
        leftSplit.classList.toggle("hidden", collapsed);
        $("btnRoomsDrawer").classList.toggle("active", !collapsed);
        $("btnRoomsDrawer").setAttribute("aria-expanded", collapsed ? "false" : "true");
      };
      $("btnSettingsDrawer").onclick = () => {
        const dr = $("settingsDrawer");
        const isOpen = dr.classList.toggle("open");
        dr.setAttribute("aria-hidden", isOpen ? "false" : "true");
        $("btnSettingsDrawer").setAttribute("aria-expanded", isOpen ? "true" : "false");
        if (isOpen) {
          _drawerOpener = document.activeElement;
          setTimeout(() => $("btnCloseSettingsDrawer").focus(), 10);
        }
      };
      $("btnTheater").onclick = () => {
        const on = document.body.classList.toggle("theater");
        $("btnTheater").classList.toggle("active", on);
        $("btnTheater").setAttribute("aria-pressed", on ? "true" : "false");
      };
      async function toggleFs() {
        if (!document.fullscreenElement) await document.documentElement.requestFullscreen().catch(() => {});
        else await document.exitFullscreen().catch(() => {});
      }
      $("btnFullscreen").onclick = toggleFs;
      $("btnExitImmersive").onclick = () => document.exitFullscreen().catch(() => {});
      document.addEventListener("fullscreenchange", () => {
        const fs = Boolean(document.fullscreenElement);
        document.body.classList.toggle("immersive", fs);
        $("btnFullscreen").classList.toggle("active", fs);
        $("btnFullscreen").setAttribute("aria-pressed", fs ? "true" : "false");
      });
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          closePopovers();
          if ($("settingsDrawer").classList.contains("open")) { e.preventDefault(); closeSettingsDrawer(); return; }
          if ($("installModal").classList.contains("visible")) { e.preventDefault(); $("btnDismissInstall").click(); return; }
        }
        if (["INPUT", "TEXTAREA", "SELECT"].includes((e.target || {}).tagName)) return;
        if (e.key === "t" || e.key === "T") $("btnTheater").click();
        if (e.key === "f" || e.key === "F") toggleFs();
      });
    }

    // ── REAL 20-Pose LivePortrait 3D Neural Rig Loader & Renderer (Anchored, Zero Floating!) ──
    async function ensureNeuralRigLoaded(iid, rigUrl) {
      if (!rigUrl || state.rigs[iid]) return;
      const rig = {
        ready: false, loading: true, meta: null, images: {},
        idleFrom: "neutral", idleTo: "neutral", idleStartMs: Date.now(), idleDurMs: 600,
        nextIdleMs: Date.now() + 2600, pathQueue: [],
        blinkStartMs: 0, nextBlinkMs: Date.now() + 3000,
        earKey: "", earStartMs: 0, earDurMs: 280, nextEarMs: Date.now() + 5200,
        curVis: "vis_sil", prevVis: "vis_sil", visMix: 1.0,
        maskCanvas: null, maskCtx: null,
      };
      state.rigs[iid] = rig;
      try {
        const manifest = await api(rigUrl);
        rig.meta = manifest;
        const frames = manifest.frames || {};
        const entries = Object.entries(frames);
        let loaded = 0;
        entries.forEach(([key, info]) => {
          const img = new Image();
          img.onload = () => {
            rig.images[key] = img;
            loaded += 1;
            if (rig.images.neutral && loaded >= Math.min(8, entries.length)) rig.ready = true;
          };
          img.src = `/api/v1/identities/${encodeURIComponent(iid)}/rig/${encodeURIComponent(info.file)}`;
        });
      } catch (e) {
        delete state.rigs[iid];
      }
    }

    function selectViseme(rig, level, speaking) {
      if (!speaking || level.energy < 0.05 || level.open < 0.05) return "vis_sil";
      const v = String(level.viseme || "").toUpperCase();
      if (v === "EE" && rig.images.vis_ee) return "vis_ee";
      if (v === "MM" && rig.images.vis_mm) return "vis_mm";
      if (level.open >= 0.62 && rig.images.vis_aa_wide) return "vis_aa_wide";
      if (level.open >= 0.36 && rig.images.vis_aa_mid) return "vis_aa_mid";
      if ((v === "OH" || level.open >= 0.16) && rig.images.vis_oh) return "vis_oh";
      return rig.images.vis_mm ? "vis_mm" : "vis_sil";
    }

    function drawFeatheredMouth(ctx, rig, visImg, w, h, alpha) {
      if (!visImg || alpha <= 0.01) return;
      if (!rig.maskCanvas || rig.maskCanvas.width !== w || rig.maskCanvas.height !== h) {
        rig.maskCanvas = document.createElement("canvas");
        rig.maskCanvas.width = w; rig.maskCanvas.height = h;
        rig.maskCtx = rig.maskCanvas.getContext("2d");
      }
      const mctx = rig.maskCtx;
      const sx = w / ((rig.meta && rig.meta.width) || 480);
      const sy = h / ((rig.meta && rig.meta.height) || 360);
      const mm = (rig.meta && rig.meta.mouth_mask) || { cx: 240, cy: 235, rx: 85, ry: 58 };
      const cx = mm.cx * sx, cy = mm.cy * sy, rx = mm.rx * sx, ry = mm.ry * sy;
      mctx.clearRect(0, 0, w, h);
      mctx.globalCompositeOperation = "source-over";
      mctx.globalAlpha = 1.0;
      mctx.drawImage(visImg, 0, 0, w, h);
      mctx.globalCompositeOperation = "destination-in";
      const maxR = Math.max(rx, ry, 40);
      mctx.save();
      mctx.translate(cx, cy);
      mctx.scale(rx / maxR, ry / maxR);
      const grad = mctx.createRadialGradient(0, 0, maxR * 0.42, 0, 0, maxR * 1.15);
      grad.addColorStop(0.0, "rgba(255,255,255,1)");
      grad.addColorStop(0.68, "rgba(255,255,255,0.92)");
      grad.addColorStop(1.0, "rgba(255,255,255,0)");
      mctx.fillStyle = grad;
      mctx.beginPath();
      mctx.arc(0, 0, maxR * 1.18, 0, Math.PI * 2);
      mctx.fill();
      mctx.restore();
      mctx.globalCompositeOperation = "source-over";

      ctx.save();
      ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
      ctx.drawImage(rig.maskCanvas, 0, 0, w, h);
      ctx.restore();
    }

    function renderNeuralRig(ctx, rig, w, h, nowMs, level, speaking) {
      const imgs = rig.images;
      const neutral = imgs.neutral;
      if (!neutral) return false;
      const curRawT = Math.max(0, Math.min(1, (nowMs - rig.idleStartMs) / Math.max(120, rig.idleDurMs)));
      if (curRawT >= 1.0) {
        if (speaking) {
          rig.pathQueue = [];
          if (rig.idleTo !== "neutral") {
            rig.idleFrom = rig.idleTo; rig.idleTo = "neutral"; rig.idleStartMs = nowMs; rig.idleDurMs = 340;
          }
        } else if (rig.pathQueue.length > 0) {
          const next = rig.pathQueue.shift();
          rig.idleFrom = rig.idleTo; rig.idleTo = imgs[next] ? next : "neutral";
          rig.idleStartMs = nowMs; rig.idleDurMs = 460;
          if (!rig.pathQueue.length) rig.nextIdleMs = nowMs + 2800 + Math.floor(Math.random() * 2600);
        } else if (nowMs >= rig.nextIdleMs) {
          const paths = [];
          if (imgs.gaze_left_1 && imgs.gaze_left_2) paths.push(["gaze_left_1", "gaze_left_2", "gaze_left_2", "gaze_left_1", "neutral"]);
          if (imgs.gaze_right_1 && imgs.gaze_right_2) paths.push(["gaze_right_1", "gaze_right_2", "gaze_right_2", "gaze_right_1", "neutral"]);
          if (imgs.nod_1 && imgs.nod_2) paths.push(["nod_1", "nod_2", "nod_1", "neutral"]);
          if (imgs.tilt_left) paths.push(["tilt_left", "tilt_left", "neutral"]);
          if (imgs.tilt_right) paths.push(["tilt_right", "tilt_right", "neutral"]);
          if (paths.length) {
            rig.pathQueue = paths[Math.floor(Math.random() * paths.length)].slice();
            rig.idleFrom = rig.idleTo; rig.idleTo = rig.pathQueue.shift();
            rig.idleStartMs = nowMs; rig.idleDurMs = 460;
          } else {
            rig.nextIdleMs = nowMs + 3200;
          }
        }
      }
      const rawT = Math.max(0, Math.min(1, (nowMs - rig.idleStartMs) / Math.max(120, rig.idleDurMs)));
      const easeT = rawT * rawT * (3 - 2 * rawT);

      // Firmly anchored portrait (no floating around the canvas!)
      ctx.save();
      const fromImg = imgs[rig.idleFrom] || neutral;
      const toImg = imgs[rig.idleTo] || neutral;
      ctx.globalAlpha = 1.0;
      ctx.drawImage(fromImg, 0, 0, w, h);
      if (toImg !== fromImg && easeT > 0.005) {
        ctx.globalAlpha = easeT;
        ctx.drawImage(toImg, 0, 0, w, h);
        ctx.globalAlpha = 1.0;
      }

      // Neutral-locked 3-stage 3D neural blink (zero head jump!)
      const atNeutral = (rig.idleTo === "neutral" && (rig.idleFrom === "neutral" || rawT >= 0.98));
      if (atNeutral && nowMs >= rig.nextBlinkMs) {
        rig.blinkStartMs = nowMs;
        rig.nextBlinkMs = nowMs + 3100 + Math.floor(Math.random() * 3400);
      }
      const bEl = rig.blinkStartMs ? (nowMs - rig.blinkStartMs) : 9999;
      if (atNeutral && bEl >= 0 && bEl < 185 && imgs.blink_closed) {
        const phase = Math.sin((bEl / 185.0) * Math.PI);
        if (phase < 0.55 && imgs.blink_half) {
          ctx.globalAlpha = Math.min(1, phase / 0.55);
          ctx.drawImage(imgs.blink_half, 0, 0, w, h);
        } else {
          if (imgs.blink_half) { ctx.globalAlpha = 1.0; ctx.drawImage(imgs.blink_half, 0, 0, w, h); }
          ctx.globalAlpha = Math.max(0, Math.min(1, (phase - 0.35) / 0.65));
          ctx.drawImage(imgs.blink_closed, 0, 0, w, h);
        }
        ctx.globalAlpha = 1.0;
      }

      // Attentive ear-perk / ear-twitch (clipped to upper ear strip)
      const earKeys = ["ear_twitch_l", "ear_twitch_r", "ear_perk"].filter(k => imgs[k]);
      if (atNeutral && earKeys.length) {
        if (nowMs >= rig.nextEarMs) {
          rig.earKey = earKeys[Math.floor(Math.random() * earKeys.length)];
          rig.earStartMs = nowMs;
          rig.earDurMs = rig.earKey === "ear_perk" ? 420 : 240;
          rig.nextEarMs = nowMs + 5400 + Math.floor(Math.random() * 5500);
        }
        const eEl = rig.earStartMs ? (nowMs - rig.earStartMs) : 9999;
        if (eEl >= 0 && eEl < rig.earDurMs && imgs[rig.earKey]) {
          ctx.save();
          ctx.beginPath(); ctx.rect(0, 0, w, Math.round(h * 0.34)); ctx.clip();
          ctx.globalAlpha = Math.pow(Math.sin((eEl / rig.earDurMs) * Math.PI), 0.75);
          ctx.drawImage(imgs[rig.earKey], 0, 0, w, h);
          ctx.restore();
        }
      }

      // Real 24fps 3D neural viseme lip-sync
      const targetVis = selectViseme(rig, level, speaking);
      if (targetVis !== rig.curVis) {
        rig.prevVis = rig.curVis; rig.curVis = targetVis; rig.visMix = 0.0;
      }
      rig.visMix = Math.min(1.0, rig.visMix + 0.42);
      if (speaking || rig.curVis !== "vis_sil" || rig.visMix < 1.0) {
        if (imgs[rig.prevVis] && rig.prevVis !== "vis_sil" && rig.visMix < 0.99) {
          drawFeatheredMouth(ctx, rig, imgs[rig.prevVis], w, h, 1.0 - rig.visMix);
        }
        if (imgs[rig.curVis] && rig.curVis !== "vis_sil") {
          drawFeatheredMouth(ctx, rig, imgs[rig.curVis], w, h, rig.visMix);
        }
      }
      ctx.restore();
      return true;
    }

    function renderVideoStage() {
      const stage = $("videoStage");
      const rs = state.roomState;
      if (!rs) return;
      const aiParts = (rs.participants || []).filter(p => p.is_ai);
      const list = aiParts.length ? aiParts : [{ identity_id: "ai", display_name: "AI Partner", accent_color: "#d4a853" }];
      stage.className = "stage-container" + (list.length === 2 ? " multi-2" : (list.length >= 3 ? " multi-3" : ""));

      const ls = rs.lipsync || {};
      const gpuBusy = ls.gpu && ls.gpu.discrete_gpu_busy;
      const tierLabel = ls.recommended_tier === "tier3_discrete_gpu"
        ? "LivePortrait 3D · RTX GPU"
        : (ls.recommended_tier === "tier2_igpu_npu"
            ? `LivePortrait 3D · Intel iGPU${gpuBusy ? " (RTX Busy)" : ""}`
            : "Portrait Canvas · 0 VRAM");

      stage.innerHTML = list.map((p, idx) => {
        const iid = p.identity_id || "ai";
        return `
          <div class="hero-frame" id="card-${esc(iid)}">
            <canvas id="canvas-${esc(iid)}" width="480" height="360"></canvas>
            <div class="stage-top-badge"><span class="dot cyan"></span>${esc(p.rig_ready ? tierLabel : "Portrait")}</div>
            ${idx === 0 ? `
              <div class="caption-ribbon">
                <div class="caption-speaker">
                  <span id="capSpeaker">✦ ${esc(state.captionSpeaker || p.display_name)}</span>
                  <span style="color:var(--cyan);font-size:10px;" id="capStatus">${rs.capturing ? "● LISTENING" : "READY"}</span>
                </div>
                <div class="caption-text" id="capText">${esc(state.captionText)}</div>
              </div>` : `
              <div class="caption-ribbon" style="padding:5px 10px;">
                <div class="caption-speaker"><span>✦ ${esc(p.display_name)}</span><span class="chip gold">AI</span></div>
              </div>`}
          </div>`;
      }).join("");

      list.forEach(p => {
        const iid = p.identity_id || "ai";
        if (p.rig_ready && p.rig_url) ensureNeuralRigLoaded(iid, p.rig_url);
        if (!state.avatarImages[iid] && p.avatar_url) {
          const img = new Image();
          img.onload = () => { state.avatarImages[iid] = img; };
          img.src = p.avatar_url;
        }
      });
    }

    function animateStage() {
      const nowPerf = performance.now() / 1000;
      const nowMs = Date.now();
      const rs = state.roomState;
      const aiParts = rs ? (rs.participants || []).filter(p => p.is_ai) : [];
      const list = aiParts.length ? aiParts : [{ identity_id: "ai", display_name: "AI Partner" }];

      for (const p of list) {
        const iid = p.identity_id || "ai";
        const canvas = document.getElementById(`canvas-${iid}`);
        if (!canvas) continue;
        const ctx = canvas.getContext("2d");
        const w = canvas.width, h = canvas.height;

        const sp = state.speaking[iid];
        let level = { open: 0, wide: 0.25, energy: 0, viseme: "SIL" };
        let isSpeaking = false;
        if (sp && sp.visemes && sp.visemes.frames && sp.visemes.frames.length) {
          const el = nowPerf - sp.startPerf;
          const idx = Math.floor(el * (sp.visemes.fps || 24));
          if (idx >= 0 && idx < sp.visemes.frames.length) {
            level = sp.visemes.frames[idx];
            isSpeaking = true;
          } else if (el > (sp.visemes.duration_sec || 0) + 0.45) {
            delete state.speaking[iid];
          }
        }
        const card = document.getElementById(`card-${iid}`);
        if (card) card.classList.toggle("speaking", isSpeaking);

        const rig = state.rigs[iid];
        if (rig && rig.ready && renderNeuralRig(ctx, rig, w, h, nowMs, level, isSpeaking)) {
          continue;
        }
        // Fallback: firmly anchored static portrait (no drifting!)
        ctx.clearRect(0, 0, w, h);
        const img = state.avatarImages[iid];
        if (img && img.complete && img.naturalWidth > 0) {
          const sc = Math.max(w / img.naturalWidth, h / img.naturalHeight);
          const dw = img.naturalWidth * sc, dh = img.naturalHeight * sc;
          ctx.drawImage(img, (w - dw) / 2, (h - dh) / 2, dw, dh);
        } else {
          ctx.fillStyle = "#08101c"; ctx.fillRect(0, 0, w, h);
          ctx.fillStyle = "#d4a853"; ctx.font = "700 22px system-ui"; ctx.textAlign = "center";
          ctx.fillText(p.display_name || "AI", w / 2, h / 2);
        }
      }
      requestAnimationFrame(animateStage);
    }

    // ── UI Renderers ──────────────────────────────────────────────────────
    function renderTopAndRooms() {
      const sel = $("selRoom");
      sel.innerHTML = state.rooms.map(r => `<option value="${esc(r.room_id)}" ${r.room_id===state.activeRoomId?'selected':''}>${esc(r.title)}</option>`).join("");
      $("roomsList").innerHTML = state.rooms.map(r => `
        <div class="speaker-card ${r.room_id===state.activeRoomId?'active':''}" style="cursor:pointer;" onclick="selectRoom('${esc(r.room_id)}')">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>${esc(r.title)}</strong><span class="chip">${esc(r.status)}</span>
          </div>
          <div style="font-size:11px;color:var(--muted);">${esc(r.audio_mode)} · ${r.utterance_count || 0} turns</div>
        </div>`).join("");
    }

    function renderParticipants() {
      const rs = state.roomState;
      if (!rs) return;
      const parts = rs.participants || [];
      $("participantsList").innerHTML = parts.map(p => {
        const sub = p.is_ai
          ? `AI · ${p.rig_ready ? 'LivePortrait 3D' : 'Portrait'} · ${p.voice_profile || 'Kokoro'}`
          : [p.role, p.diar_cluster ? `Cluster ${p.diar_cluster}` : "", p.mic_device_name ? p.mic_device_name : p.source_type].filter(Boolean).join(" · ");
        const vuKey = p.is_ai ? "ai" : (p.mic_device_id ? `mic:${p.mic_device_id}` : "shared_aec_mic");
        const db = state.micDbByChannel[vuKey] ?? -96;
        const pct = p.is_ai ? (state.speaking[p.identity_id || "ai"] ? 78 : 6) : Math.max(4, Math.min(100, Math.round((db + 62) * 2.2)));
        return `
          <div class="speaker-card ${p.is_ai ? 'ai' : ''}">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <strong style="color:${p.is_ai ? 'var(--gold)' : 'var(--text)'};">${esc(p.display_name)}</strong>
              <div style="display:flex;align-items:center;gap:5px;">
                <span class="chip ${p.is_ai ? 'gold' : 'cyan'}">${esc(p.is_ai ? 'AI' : p.role)}</span>
                <button class="btn-sm" onclick="removeParticipant('${esc(p.participant_id)}')" title="Remove">✕</button>
              </div>
            </div>
            <div style="font-size:11px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(sub)}</div>
            <div class="vu-track"><div class="vu-fill" style="width:${pct}%;"></div></div>
          </div>`;
      }).join("") || `<div style="color:var(--muted);font-size:12px;">Talk into the mic or click + Add to bind mics/speakers.</div>`;
    }

    function renderIdentities() {
      $("identitiesList").innerHTML = state.identities.map(id => `
        <div class="speaker-card ai">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>${esc(id.display_name)}</strong><span class="chip gold">${id.avatar_exists ? 'Ready' : 'Orb'}</span>
          </div>
          <div style="font-size:11px;color:var(--muted);">${esc(id.voice_profile || id.kokoro_voice)}</div>
        </div>`).join("");
    }

    function renderControlsAndTelemetry() {
      const rs = state.roomState;
      if (!rs) return;
      const r = rs.room;
      $("selAudioMode").value = r.audio_mode;
      $("selAiMode").value = r.ai_mode;
      $("selBrainMode").value = r.voice_brain_mode;
      $("btnAec").textContent = `Hardware AEC: ${r.aec_enabled ? 'ON' : 'OFF'}`;
      $("btnRadio").textContent = `Radio 10s Pause: ${r.radio_mode ? 'ON' : 'OFF'}`;

      const aShort = { hybrid: "Hybrid", shared_mic_diarized: "Diarized", multi_mic_per_person: "Multi-Mic" }[r.audio_mode] || r.audio_mode;
      const aiShort = { live_conversational: "Full-Duplex", wake_word_or_direct: "Wake-Word", whisper_approval: "Whisper", listen_and_transcribe: "Scribe" }[r.ai_mode] || r.ai_mode;
      $("btnModePop").textContent = `${aShort} · ${aiShort} ▾`;

      const goBtn = $("btnCaptureToggle");
      goBtn.textContent = rs.capturing ? "● Listening (Stop)" : "🎙 Go Live";
      goBtn.classList.toggle("live", Boolean(rs.capturing));

      // Header Status Pills
      const nemo = rs.nemotron || {};
      $("pillNemo").innerHTML = `<span class="dot ${nemo.ready ? 'ok' : ''}"></span>${nemo.worker_running ? 'Nemotron Warm' : (nemo.ready ? 'Nemotron Ready' : 'Nemotron Missing')}`;

      const ls = rs.lipsync || {};
      const gpuBusy = ls.gpu && ls.gpu.discrete_gpu_busy;
      const lsText = ls.recommended_tier === "tier3_discrete_gpu"
        ? "LivePortrait 3D · RTX GPU"
        : (ls.recommended_tier === "tier2_igpu_npu"
            ? `LivePortrait 3D · Intel iGPU / Auto-RTX`
            : "Portrait Canvas · 0 VRAM");
      $("pillLipsync").innerHTML = `<span class="dot cyan"></span>${lsText}`;

      // Volume sync
      const vol = rs.volume || {};
      if (vol.system && vol.system.ok) {
        $("rngSysVol").value = vol.system.volume_pct;
        $("lblSysVol").textContent = vol.system.volume_pct + "%";
        $("btnVolPop").textContent = `🔊 ${vol.system.volume_pct}%`;
      }
      if (vol.ai_volume_pct) {
        $("rngAiVol").value = vol.ai_volume_pct;
        $("lblAiVol").textContent = vol.ai_volume_pct + "%";
      }

      // Queue badge
      const qLen = (rs.speech_queue || []).length;
      $("queueCount").textContent = String(qLen);
      $("hdrQueueBadge").textContent = String(qLen);
      $("hdrQueueBadge").style.display = qLen > 0 ? "inline-block" : "none";
      $("queueList").innerHTML = (rs.speech_queue || []).map(q => `
        <div class="speaker-card ai">
          <div style="display:flex;justify-content:space-between;"><strong>${esc(q.speaker_name)}</strong><span class="chip">${esc(q.owner_agent || 'brain')}</span></div>
          <div style="font-size:12px;">${esc(q.text)}</div>
          <div style="display:flex;gap:6px;">
            <button class="btn-sm gold" onclick="approveQueue('${esc(q.item_id)}')">Approve & Speak</button>
            <button class="btn-sm" onclick="dismissQueue('${esc(q.item_id)}')">Dismiss</button>
          </div>
        </div>`).join("") || `<div style="color:var(--muted);font-size:12px;">No pending whispered replies.</div>`;

      // Hardware telemetry drawer
      const d = state.doctor;
      if (d) {
        const g = (d.lipsync && d.lipsync.gpu) || {};
        $("doctorBox").innerHTML = `
          <div><strong>Nemotron ASR+Diar:</strong> <span style="color:var(--green);">${d.nemotron?.worker_running ? 'WARM ON GPU' : (d.nemotron?.ready ? 'READY' : 'MISSING')}</span></div>
          <div><strong>RTX GPU:</strong> ${g.available ? `${g.best_utilization_pct}% util · ${g.best_free_vram_mb} MB free (${g.discrete_gpu_busy ? 'Auto → iGPU' : 'RTX Active'})` : 'Not detected'}</div>
          <div><strong>Intel iGPU / NPU:</strong> ${d.lipsync?.igpu_npu?.igpu_name || 'N/A'} · ${d.lipsync?.igpu_npu?.npu_name || ''}</div>
          <div><strong>Windows AEC:</strong> ${d.aec_supported ? 'SUPPORTED' : 'STANDARD'} · Mics: ${(d.audio_devices?.inputs || []).length}</div>
          <div><strong>Voice Brain:</strong> ${d.voice_brain?.openvino_venv_ready ? 'OpenVINO iGPU/NPU Ready' : 'Model Manager / MCP'}</div>
          <div><strong>Speech / Board:</strong> ${d.ecosystem?.speech_daemon?.online ? 'Speech ON' : 'Speech OFF'} · ${d.ecosystem?.agent_board?.online ? 'Board ON' : 'Board OFF'}</div>`;
      }
    }

    function renderTranscript() {
      const rs = state.roomState;
      if (!rs) return;
      const list = $("transcriptList");
      const utts = rs.utterances || [];
      if (utts.length) {
        const last = utts[utts.length - 1];
        state.captionSpeaker = last.speaker_name;
        state.captionText = last.text;
        if ($("capSpeaker")) $("capSpeaker").textContent = `✦ ${state.captionSpeaker}`;
        if ($("capText")) $("capText").textContent = state.captionText;
      }
      list.innerHTML = utts.map(u => {
        const ts = (u.started_at || "").slice(11, 19);
        const cl = u.raw_diar_cluster ? `<span class="chip">${esc(u.raw_diar_cluster)}</span>` : "";
        const actionBtn = u.is_ai
          ? `<button class="btn-sm" onclick="repeatSpeech()">↻ Repeat</button>`
          : `<button class="btn-sm" onclick="promptRelabel('${esc(u.utterance_id)}','${esc(u.raw_diar_cluster || '')}','${esc(u.speaker_name)}')">Rename</button>`;
        return `
          <div class="turn ${u.is_ai ? 'ai' : ''}">
            <div class="turn-head">
              <div class="turn-who">
                <span>${esc(u.speaker_name)}</span>
                <span class="chip ${u.is_ai ? 'gold' : 'cyan'}">${esc(u.is_ai ? 'AI' : u.speaker_role)}</span>
                ${cl}
              </div>
              <div style="display:flex;align-items:center;gap:8px;color:var(--muted);">
                <span>${esc(ts)}</span>${actionBtn}
              </div>
            </div>
            <div class="turn-body">${esc(u.text)}</div>
          </div>`;
      }).join("") || `<div style="text-align:center;color:var(--muted);padding:20px;">Click <strong>🎙 Go Live</strong> below to start full-duplex Nemotron diarized conversation.</div>`;
      list.scrollTop = list.scrollHeight;
    }

    async function refreshHostingAndLan() {
      const h = await api("/api/v1/hosting");
      state.hosting = h;
      const isLan = h.mode === "intranet";
      $("hostingLabel").textContent = isLan ? "INTRANET (LAN)" : "LOCAL ONLY";
      $("hostingDot").className = "dot " + (isLan ? "ok" : "gold");
      $("lanBadge").textContent = isLan ? "ACTIVE" : "OFF";
      if (!isLan) {
        $("lanShareArea").innerHTML = `
          <div style="font-size:12px;color:var(--muted);">Turn on LAN QR so phones, tablets, or laptops on your Wi-Fi can join with their own mic & live captions.</div>
          <button class="btn-sm gold" style="padding:8px;" onclick="toggleHostingMode()">Enable LAN QR Join</button>`;
        return;
      }
      try {
        const share = await api("/api/v1/hosting/share");
        const pairUrl = share.mdns_url || share.ip_url || "";
        const joinUrl = pairUrl ? pairUrl.replace("/#pair=", "/join#pair=") : "";
        $("lanShareArea").innerHTML = `
          <div class="qr-box">${share.qr_svg || ''}</div>
          <div style="font-size:11px;color:var(--muted);text-align:center;">Scan on phone or tablet to join room</div>
          <div style="display:flex;gap:6px;justify-content:center;">
            <button class="btn-sm" onclick="navigator.clipboard.writeText('${esc(joinUrl)}')">Copy Link</button>
            <button class="btn-sm" onclick="toggleHostingMode()">Disable LAN</button>
          </div>`;
      } catch {
        $("lanShareArea").innerHTML = `<div style="font-size:12px;color:var(--muted);">LAN active.</div>`;
      }
    }

    // ── SSE Real-Time Events ──────────────────────────────────────────────
    function connectSse(roomId) {
      if (state.sse) { state.sse.close(); state.sse = null; }
      const es = new EventSource(`/api/v1/rooms/${encodeURIComponent(roomId)}/events`);
      state.sse = es;
      es.onmessage = (ev) => {
        try {
          const { event, data } = JSON.parse(ev.data);
          if (event === "audio_level") {
            state.micDbByChannel[data.channel || "shared_aec_mic"] = data.db ?? -96;
            renderParticipants();
          } else if (event === "ear_perk") {
            Object.values(state.rigs).forEach(r => { if (r.images.ear_perk) { r.earKey = "ear_perk"; r.earStartMs = Date.now(); r.earDurMs = 450; } });
          } else if (event === "utterance_partial") {
            if ($("capSpeaker")) $("capSpeaker").textContent = `🎙 ${data.speaker || 'Listening...'}`;
            if ($("capText")) $("capText").textContent = data.text || "";
          } else if (event === "utterance_final" && data.utterance && state.roomState) {
            state.roomState.utterances.push(data.utterance);
            renderTranscript();
          } else if (event === "ai_speaking") {
            const iid = data.identity_id || "ai";
            state.speaking[iid] = { ...data, startPerf: performance.now() / 1000 };
            if ($("capSpeaker")) $("capSpeaker").textContent = `✦ ${data.speaker_name || 'AI'}`;
            if ($("capText")) $("capText").textContent = data.text || "";
          } else if (event === "ai_stopped") {
            delete state.speaking[data.identity_id || "ai"];
          } else if (["room_updated", "queue_update", "capture_started", "capture_stopped"].includes(event)) {
            if (state.activeRoomId) loadRoom(state.activeRoomId, false);
          }
        } catch {}
      };
    }

    // ── Data Loading & Actions ────────────────────────────────────────────
    async function loadAll() {
      const [roomsRes, devRes, idRes, docRes] = await Promise.all([
        api("/api/v1/rooms"), api("/api/v1/devices"), api("/api/v1/identities"), api("/api/v1/doctor"),
      ]);
      state.rooms = roomsRes.rooms || [];
      state.devices = devRes;
      state.identities = idRes.identities || [];
      state.doctor = docRes;
      renderTopAndRooms();
      renderIdentities();
      if (!state.activeRoomId && state.rooms.length) await selectRoom(state.rooms[0].room_id);
      else if (state.activeRoomId) await loadRoom(state.activeRoomId, false);
      await refreshHostingAndLan();
    }

    async function selectRoom(rid) {
      state.activeRoomId = rid;
      renderTopAndRooms();
      await loadRoom(rid, true);
    }

    async function loadRoom(rid, reconnectSse = false) {
      state.roomState = await api(`/api/v1/rooms/${encodeURIComponent(rid)}`);
      renderVideoStage();
      renderParticipants();
      renderControlsAndTelemetry();
      renderTranscript();
      if (reconnectSse) connectSse(rid);
    }

    async function patchControls(patch) {
      if (!state.activeRoomId) return;
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}`, { method: "PATCH", body: JSON.stringify(patch) });
      await loadRoom(state.activeRoomId, false);
    }

    window.selectRoom = selectRoom;
    window.toggleHostingMode = async () => {
      const next = (state.hosting && state.hosting.mode === "intranet") ? "local_only" : "intranet";
      await api("/api/v1/hosting", { method: "POST", body: JSON.stringify({ mode: next, require_auth: true }) });
      await refreshHostingAndLan();
    };
    window.repeatSpeech = async () => {
      if (!state.activeRoomId) return;
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/repeat`, { method: "POST", body: JSON.stringify({ boost_volume: false }) }).catch(e => alert(e.message));
    };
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
    window.approveQueue = async (id) => api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/queue/${encodeURIComponent(id)}/approve`, { method: "POST", body: "{}" });
    window.dismissQueue = async (id) => { await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/queue/${encodeURIComponent(id)}/dismiss`, { method: "POST", body: "{}" }); await loadRoom(state.activeRoomId, false); };

    // ── Event Wiring ──────────────────────────────────────────────────────
    $("selRoom").onchange = (e) => selectRoom(e.target.value);
    $("pillHosting").onclick = toggleHostingMode;
    $("btnModePop").onclick = () => { $("popVol").classList.remove("open"); $("popMode").classList.toggle("open"); };
    $("btnVolPop").onclick = () => { $("popMode").classList.remove("open"); $("popVol").classList.toggle("open"); };
    $("btnRepeat").onclick = () => window.repeatSpeech();
    $("btnBargeStop").onclick = () => api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/stop-speaking`, { method: "POST", body: "{}" });

    $("btnCaptureToggle").onclick = async () => {
      if (!state.activeRoomId) return;
      if (state.roomState && state.roomState.capturing) {
        await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/capture/stop`, { method: "POST", body: "{}" });
      } else {
        showLoader("Warming NVIDIA Nemotron ASR + Diarization & Hardware AEC...");
        try {
          await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/capture/start`, { method: "POST", body: "{}" });
        } catch (err) { alert("Could not start capture: " + err.message); }
        finally { hideLoader(); }
      }
      await loadRoom(state.activeRoomId, false);
    };

    $("selAudioMode").onchange = (e) => patchControls({ audio_mode: e.target.value });
    $("selAiMode").onchange = (e) => patchControls({ ai_mode: e.target.value });
    $("selBrainMode").onchange = (e) => patchControls({ voice_brain_mode: e.target.value });
    $("btnAec").onclick = () => patchControls({ aec_enabled: !state.roomState.room.aec_enabled });
    $("btnRadio").onclick = () => patchControls({ radio_mode: !state.roomState.room.radio_mode });

    $("rngSysVol").oninput = (e) => { $("lblSysVol").textContent = e.target.value + "%"; $("btnVolPop").textContent = `🔊 ${e.target.value}%`; };
    $("rngSysVol").onchange = (e) => api("/api/v1/volume", { method: "POST", body: JSON.stringify({ system_volume_pct: Number(e.target.value) }) });
    $("rngAiVol").oninput = (e) => { $("lblAiVol").textContent = e.target.value + "%"; };
    $("rngAiVol").onchange = (e) => api("/api/v1/volume", { method: "POST", body: JSON.stringify({ ai_volume_pct: Number(e.target.value) }) });

    $("btnPresenceCheck").onclick = async () => {
      $("btnPresenceCheck").textContent = "📷 Checking...";
      try {
        const res = await api("/api/v1/presence/check", { method: "POST", body: JSON.stringify({ wake: true }) });
        const summary = res.ok
          ? `${res.present ? 'Present' : 'Away'} · ${res.face_count} face(s) · Distance: ${res.distance_estimate} · Suggested Vol: ${res.suggested_volume_pct}%`
          : (res.hint || "Camera presence service offline");
        $("presenceBox").textContent = summary;
        if ($("capSpeaker")) $("capSpeaker").textContent = "📷 Camera Presence";
        if ($("capText")) $("capText").textContent = summary;
      } finally {
        $("btnPresenceCheck").textContent = "📷 Presence";
      }
    };

    $("btnTestToast").onclick = () => api("/api/v1/attention/toast", {
      method: "POST",
      body: JSON.stringify({ room_id: state.activeRoomId, prompt_text: "Hey! Got a moment to talk in Live Chat?", speak_aloud: false }),
    });

    $("btnSpeakAsAi").onclick = async () => {
      closePopovers();
      const txt = $("msgInput").value.trim() || "Hello! LivePortrait 3D lip-sync and adaptive audio are calibrated and ready whenever you want to talk.";
      $("msgInput").value = "";
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/speak`, {
        method: "POST", body: JSON.stringify({ text: txt, confirm_speak: true, dry_run: false }),
      });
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
      const micId = prompt(`Optional dedicated mic device ID (leave blank for shared AEC diarized mic):\n${mics}`, "") || "";
      const micObj = (state.devices.inputs || []).find(d => String(d.device_id) === micId.trim());
      await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/participants`, {
        method: "POST",
        body: JSON.stringify({
          display_name: name.trim(), role: role.trim(),
          source_type: micObj ? "dedicated_mic" : "shared_mic",
          mic_device_id: micObj ? String(micObj.device_id) : "",
          mic_device_name: micObj ? micObj.name : "",
        }),
      });
      await loadRoom(state.activeRoomId, false);
    };
    $("btnSyncMeet").onclick = async () => { await api("/api/v1/identities/sync-meet", { method: "POST", body: "{}" }); await loadAll(); };
    $("btnRefreshDoctor").onclick = loadAll;
    $("btnExport").onclick = async () => {
      const res = await api(`/api/v1/rooms/${encodeURIComponent(state.activeRoomId)}/export`, { method: "POST", body: "{}" });
      alert(`Exported SHA-256 verified bundle:\n${res.bundle_dir}`);
    };

    // Origin-Guarded PWA Install
    const isCanonical = window.location.protocol === "https:" && window.location.hostname.toLowerCase() === "roshi.livechat.local";
    if (isCanonical && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
      window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); state.deferredPrompt = e; $("btnInstallApp").style.display = "inline-flex"; });
      api("/api/v1/app/status").then(st => { if (!st.installed && !st.dismissed) { $("btnInstallApp").style.display = "inline-flex"; } }).catch(() => {});
    }
    $("btnInstallApp").onclick = () => { $("installModal").classList.add("visible"); $("installModal").setAttribute("aria-hidden", "false"); $("btnDismissInstall").focus(); };
    $("btnDismissInstall").onclick = async () => { $("installModal").classList.remove("visible"); $("installModal").setAttribute("aria-hidden", "true"); await api("/api/v1/app/dismiss-install", { method: "POST", body: "{}" }).catch(() => {}); };
    $("btnConfirmInstall").onclick = async () => {
      $("installModal").classList.remove("visible");
      $("installModal").setAttribute("aria-hidden", "true");
      if (state.deferredPrompt) { state.deferredPrompt.prompt(); state.deferredPrompt = null; }
      await api("/api/v1/app/install", { method: "POST", body: "{}" }).catch(() => {});
      $("btnInstallApp").style.display = "none";
    };

    initLcI18n();
    initLayoutControls();
    loadAll();
    requestAnimationFrame(animateStage);
  </script>
</body>
</html>
"""

LAN_JOIN_HTML = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Join Roshi Live Chat Room</title>
  <style>
    * { box-sizing: border-box; }
    html, body { max-width: 100%; overflow-x: hidden; }
    body { margin:0; background:#070e19; color:#eef4ff; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; padding:14px; }
    :focus-visible { outline: 2px solid #38bdf8; outline-offset: 2px; border-radius: 6px; }
    .skip-link { position:fixed; top:-120px; inset-inline-start:12px; z-index:999; background:#f3cc7a; color:#070e19; font-weight:700; padding:8px 12px; border-radius:8px; text-decoration:none; }
    .skip-link:focus, .skip-link:focus-visible { top:10px; }
    .sr-only { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0; }
    .wrap { max-width:540px; margin:0 auto; display:flex; flex-direction:column; gap:12px; }
    .card { background:#101d33; border:1px solid rgba(212,168,83,0.28); border-radius:14px; padding:14px; display:flex; flex-direction:column; gap:10px; }
    .head-row { display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; }
    h1, h2 { margin:0; color:#d4a853; font-size:17px; }
    label { font-size:12px; color:#94a3b8; }
    input, select, button { border-radius:10px; padding:10px 12px; font-size:15px; border:1px solid rgba(148,163,184,0.25); background:#0a1322; color:#eef4ff; max-width:100%; }
    button { background:rgba(212,168,83,0.22); border-color:#d4a853; color:#fef3c7; font-weight:700; cursor:pointer; }
    button.recording { background:rgba(251,113,133,0.28); border-color:#fb7185; color:#ffe4e6; }
    #log { max-height:42vh; overflow-y:auto; display:flex; flex-direction:column; gap:8px; }
    .turn { background:#091220; border-inline-start:3px solid #38bdf8; border-radius:8px; padding:8px 10px; font-size:14px; }
    .turn.ai { border-inline-start-color:#d4a853; }
  </style>
</head>
<body>
  <a class="skip-link" href="#main-join" id="joinSkipLink">Skip to join form</a>
  <main class="wrap" id="main-join" tabindex="-1">
    <div class="card">
      <div class="head-row">
        <h1 id="joinTitle">✦ Join Roshi Live Chat</h1>
        <select id="joinLocaleSelect" aria-label="Language" style="padding:5px 8px;font-size:12px;"></select>
      </div>
      <div id="joinForm" style="display:flex;flex-direction:column;gap:8px;">
        <label for="nameIn" id="lblName">Your name</label>
        <input id="nameIn" placeholder="Your name (e.g. Jordan)" />
        <label for="roleIn" id="lblRole">Role</label>
        <select id="roleIn">
          <option value="participant">Participant</option>
          <option value="supervisor">Supervisor / Moderator</option>
          <option value="host">Host</option>
          <option value="observer">Observer</option>
        </select>
        <button type="button" id="btnJoin">Join Active Room</button>
      </div>
      <div id="liveControls" style="display:none;flex-direction:column;gap:8px;">
        <div id="roomTitle" style="font-size:13px;color:#38bdf8;font-weight:700;" aria-live="polite"></div>
        <button type="button" id="btnMic">🎙 Tap to Speak (Send Voice Turn)</button>
        <div style="display:flex;gap:6px;">
          <label for="txtIn" class="sr-only">Message</label>
          <input id="txtIn" style="flex:1;" placeholder="Or type a message..." />
          <button type="button" id="btnTxt">Send</button>
        </div>
      </div>
    </div>
    <div class="card">
      <h2 style="font-size:12px;color:#d4a853;font-weight:700;text-transform:uppercase;" id="lblTranscript">Live Room Transcript</h2>
      <div id="log" role="log" aria-live="polite"></div>
    </div>
  </main>
  <audio id="remoteAiAudio" autoplay playsinline></audio>
  <script>
    (function initJoinI18n() {
      const LOCALES = ["en","es","zh","hi","ar","pt","fr","ja","de","ko"];
      const LABELS = {en:"English",es:"Español",zh:"中文",hi:"हिन्दी",ar:"العربية",pt:"Português",fr:"Français",ja:"日本語",de:"Deutsch",ko:"한국어"};
      const TXT = {
        en: {skip:"Skip to join form",title:"✦ Join Roshi Live Chat",join:"Join Active Room"},
        es: {skip:"Saltar al formulario",title:"✦ Unirse a Roshi Live Chat",join:"Unirse a la sala"},
        zh: {skip:"跳到加入表单",title:"✦ 加入 Roshi 实时对话",join:"加入当前房间"},
        hi: {skip:"जॉइन फ़ॉर्म पर जाएँ",title:"✦ रोशी लाइव चैट से जुड़ें",join:"सक्रिय रूम में शामिल हों"},
        ar: {skip:"الانتقال إلى نموذج الانضمام",title:"✦ الانضمام إلى دردشة روشي المباشرة",join:"الانضمام إلى الغرفة النشطة"},
        pt: {skip:"Pular para formulário",title:"✦ Entrar no Roshi Live Chat",join:"Entrar na sala ativa"},
        fr: {skip:"Aller au formulaire",title:"✦ Rejoindre Roshi Live Chat",join:"Rejoindre la salle"},
        ja: {skip:"参加フォームへ",title:"✦ Roshi Live Chat に参加",join:"ルームに参加"},
        de: {skip:"Zum Beitrittsformular",title:"✦ Roshi Live Chat beitreten",join:"Aktivem Raum beitreten"},
        ko: {skip:"참여 양식으로 건너뛰기",title:"✦ Roshi 라이브 챗 참여",join:"활성 방 참여"}
      };
      function norm(t) {
        if (!t) return "";
        const c = String(t).trim().replace(/_/g, "-");
        try {
          if (typeof Intl !== "undefined" && typeof Intl.Locale === "function") {
            const l = new Intl.Locale(c);
            const m = typeof l.maximize === "function" ? l.maximize() : l;
            const b = (m.language || l.language || "").toLowerCase();
            if (LOCALES.includes(b)) return b;
          }
        } catch {}
        const p = c.toLowerCase().split("-")[0];
        return LOCALES.includes(p) ? p : "";
      }
      function pick() {
        try { const q = norm(new URLSearchParams(window.location.search || "").get("lang") || ""); if (q) return q; } catch {}
        try { const s = norm(localStorage.getItem("roshi_lc_join_locale") || ""); if (s) return s; } catch {}
        for (const c of [].concat(navigator.languages || [], navigator.language || [])) { const m = norm(c); if (m) return m; }
        return "en";
      }
      function apply(loc, persist) {
        const code = LOCALES.includes(loc) ? loc : "en";
        const d = TXT[code] || TXT.en;
        document.documentElement.lang = code;
        document.documentElement.dir = code === "ar" ? "rtl" : "ltr";
        document.getElementById("joinSkipLink").textContent = d.skip;
        document.getElementById("joinTitle").textContent = d.title;
        document.getElementById("btnJoin").textContent = d.join;
        const sel = document.getElementById("joinLocaleSelect");
        if (sel && sel.value !== code) sel.value = code;
        if (persist) { try { localStorage.setItem("roshi_lc_join_locale", code); } catch {} }
      }
      const sel = document.getElementById("joinLocaleSelect");
      if (sel) {
        for (const c of LOCALES) { const o = document.createElement("option"); o.value = c; o.textContent = LABELS[c] || c; sel.appendChild(o); }
        sel.addEventListener("change", (ev) => apply(ev.target.value, true));
      }
      apply(pick(), false);
    })();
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
