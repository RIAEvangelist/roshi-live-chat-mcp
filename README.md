<!-- mcp-name: io.github.RIAEvangelist/roshi-live-chat-mcp -->

<p align="center">
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/">
    <img src="assets/roshi-live-chat-mcp-header.png" alt="Roshi's Live Chat MCP — 100% Local Multi-Person & Multi-AI Bidirectional Voice + Video Chat Studio" width="100%" />
  </a>
</p>

<h1 align="center">Roshi's Live Chat MCP</h1>

<p align="center">
  <strong>100% Local Multi-Person &amp; Multi-AI Bidirectional Live Voice + Talking-Head Video Chat Studio — Persistent NVIDIA Nemotron-3-Diarization, Hardware AEC, Multi-Mic &amp; LAN QR Rooms, and 3-Tier AI Lip-Sync</strong>
</p>

<p align="center">
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/"><strong>Documentation Site</strong></a> ·
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/modes.html">Room Modes &amp; AEC</a> ·
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/video-brain.html">3-Tier Video &amp; Voice Brain</a> ·
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/tools.html">MCP Tools &amp; CLI</a> ·
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/setup.html">Install &amp; Setup</a> ·
  <a href="https://roshi.thewizardnexus.com/"><strong>Roshi MCP Storefront</strong></a> ·
  <a href="https://thewizardnexus.com/"><strong>TWiN Hub</strong></a> ·
  <a href="https://github.com/RIAEvangelist/roshi-live-chat-mcp"><strong>GitHub Repository</strong></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.1.0-d4a853?style=flat-square" alt="Version 0.1.0" />
  <img src="https://img.shields.io/badge/python-%3E%3D3.10-38bdf8?style=flat-square" alt="Python >= 3.10" />
  <img src="https://img.shields.io/badge/MCP-stdio%20%7C%20Streamable%20HTTP-0e192b?style=flat-square" alt="MCP" />
  <img src="https://img.shields.io/badge/hosts-Hermes%20%7C%20Antigravity%20%7C%20Codex%20%7C%20Claude%20%7C%20VS%20Code-d4a853?style=flat-square" alt="Multi-AI Hosts" />
  <img src="https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-38bdf8?style=flat-square" alt="Platforms" />
  <img src="https://img.shields.io/badge/license-MIT-34d399?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <strong>Available On:</strong>
  <a href="https://pypi.org/project/roshi-live-chat-mcp/">PyPI</a> ·
  <a href="https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.RIAEvangelist/roshi-live-chat-mcp">Official MCP Registry</a> ·
  <a href="https://github.com/RIAEvangelist/roshi-live-chat-mcp/releases">GitHub Releases</a> ·
  <a href="https://glama.ai/mcp/servers/@RIAEvangelist/roshi-live-chat-mcp"><strong>Glama Directory</strong></a> ·
  <a href="https://github.com/RIAEvangelist/roshi-live-chat-mcp">GitHub Repository</a>
</p>

<p align="center">
  <a href="https://glama.ai/mcp/servers/@RIAEvangelist/roshi-live-chat-mcp">
    <img width="380" height="200" src="https://glama.ai/mcp/servers/@RIAEvangelist/roshi-live-chat-mcp/badge" alt="Roshi's Live Chat MCP on Glama" />
  </a>
</p>

> **100% Local-First Notice:** `roshi-live-chat-mcp` is designed to be **installed and run locally on your own machine, device, or private server** — never a cloud SaaS. All live microphone audio, NVIDIA Nemotron streaming ASR & diarization, AI talking-head video, speaker rosters, and SHA-256 SQLite FTS5 room transcripts stay strictly on hardware you control under your OS-native `TWiN/Roshi-MCP/live-chat/` directory. Local-Only (`127.0.0.1`) by default; optional Intranet (LAN) multi-device QR join is strictly opt-in with Bearer + `HttpOnly` cookie authentication.

---

## What It Does

- **Persistent Warm NVIDIA Nemotron-3.5 ASR + Nemotron-3-Diarization**:
  - Wraps the native `NeMo-Speech.cpp` C ABI (`nemo_speech_asr_c.dll` / `libnemo_speech_asr_c.so`) inside a single warm GPU worker (`~0.6s` load once, zero per-turn cold reload).
  - Delivers live streaming interim captions, word-level timestamps, and real-time multi-speaker diarization tags (`D0`, `D1`, `D2`, `D3`) with non-destructive 1-click speaker naming.
- **Hardware Acoustic Echo Cancellation (AEC) & Instant Barge-In**:
  - Native Windows Voice Capture DSP (`SINGLE_CHANNEL_AEC` source mode + silent WASAPI reference stream) keeps the room microphone continuously hot while AI speaks — no echo loops and no dead zones.
  - Exact `speech_id` interruptible playback stops AI audio in `< 20 ms` the moment a human begins speaking (`barge_in_enabled=True`).
- **Controllable Multi-Person Room Modes (Switch Live Anytime)**:
  - **`shared_mic_diarized`**: Multiple people around one central desk/room microphone separated automatically by NVIDIA Nemotron-3-Diarization + hardware AEC.
  - **`multi_mic_per_person`**: Plug multiple USB, Bluetooth, or lavalier microphones into one central computer and bind each mic 1-to-1 to a named participant & role — ideal for moderated or supervised multi-person rooms with crisp zero-crosstalk speaker attribution.
  - **`hybrid`**: Combine the central AEC diarized room mic, dedicated per-person local mics, AND remote phones/tablets/laptops joining over private LAN via the offline QR `/join` companion page in one unified live timeline.
- **Controllable AI Participation Modes**:
  - **`listen_and_transcribe`** (silent multi-person scribe), **`whisper_approval`** (stages AI replies for 1-click approval), **`wake_word_or_direct`** (AI replies only when addressed by name), and **`live_conversational`** (full-duplex bidirectional voice + optional `radio_mode` 10-second quiet fallback).
- **3-Tier Real-Time AI Talking-Head Video & Dual Voice Brain**:
  - Reuses the 3-tier lip-sync engine and canonical AI portraits from `roshi-google-meet-mcp` — **Tier 1** (0 MB VRAM 24 fps Canvas2D viseme + eye blinks + ear-perk), **Tier 2** (Intel iGPU/NPU OpenVINO LivePortrait ONNX at 0% RTX load), and **Tier 3** (discrete RTX GPU neural lip-sync with automatic busy cascade).
  - **Dual AI Reply Engine**: Instant sub-second local conversational replies via warm OpenVINO GenAI (`GPU.0` / `NPU`) or `roshi-model-manager-mcp` LLM, **plus** full MCP / SSE / `roshi-agent-board-mcp` thread control for Antigravity, Hermes, OpenClaw, Codex, and Claude Code.
- **SHA-256 SQLite FTS5 Transcript Vault & Studio (`https://roshi.livechat.local/`)**:
  - Resizable & collapsible 3-column Studio with Theater Mode (`T`), Immersive Fullscreen (`F`), animated Zen mokugyo loader, full-text FTS5 search, and SHA-256 verified Markdown / JSON / SRT / `manifest.json` exports.

---

## Quick Start (Hermes, OpenClaw, Antigravity, Codex, Claude Code, VS Code & CLI)

```bash
git clone https://github.com/RIAEvangelist/roshi-live-chat-mcp.git
cd roshi-live-chat-mcp
python bootstrap_mcp.py
```

Or run the standalone CLI / Studio daemon directly:

```bash
pip install -e .
roshi-live-chat-cli doctor
roshi-live-chat-cli devices
roshi-live-chat-cli hosting start
```

Open **`https://roshi.livechat.local/`** (registered on-demand with `roshi-server-manager-mcp` at `https://roshi.servers.local/`, `auto_start=False`).

---

## Accessibility & Internationalization (WAI-ARIA 1.2 + 10 Locales)

- **WAI-ARIA 1.2 & Keyboard Ergonomics:** Semantic landmarks, skip-to-content navigation, accessible labels and live status regions across [`site/app.js`](site/app.js) and [`live_chat_mcp/dashboard_ui.py`](live_chat_mcp/dashboard_ui.py).
- **10 Languages with RTL Support (`Intl.Locale`):** Browser auto-detection and switcher support for `en`, `es`, `zh`, `hi`, `ar` (RTL `dir="rtl"`), `pt`, `fr`, `ja`, `de`, and `ko`.

## The Wizard Nexus (TWiN) & Roshi Ecosystem

- **TWiN Hub & Architecture:** [thewizardnexus.com](https://thewizardnexus.com/) · [Technology Overview](https://thewizardnexus.com/technology.html)
- **Roshi MCP Storefront:** [roshi.thewizardnexus.com](https://roshi.thewizardnexus.com/) (a la carte & suite bundles)
- **Connected TWiN Platforms:** [PreCrisis AI](https://precrisis.ai/) · [Redress](https://redress.thewizardnexus.com/) · [Sentinel](https://sentinel.thewizardnexus.com/)

## Ecosystem Integration

- **Server Manager (`https://roshi.servers.local/`)**: Canonical HTTPS routing, on-demand wake, mDNS/QR sharing, and Local-Only / Intranet policy sync (`port 8814`).
- **Speech MCP (`https://roshi.speech.local/`)**: Local Kokoro-82M / NVIDIA Magpie / Qwen3-TTS voice synthesis per AI identity.
- **Google Meet MCP (`https://roshi.meet.local/`)**: Automatically shares prepared canonical AI portraits, identities, and the local OpenVINO / LivePortrait cache with zero duplicate multi-GB downloads.
- **Model Manager (`https://roshi.models.local/`) & Environment (`https://roshi.env.local/`)**: Local LLM discovery and GPU VRAM awareness.
- **Agent Board (`https://roshi.board.local/`)**: Real-time room utterance broadcasts and multi-AI coordination across Antigravity, Hermes, Codex, and Claude Code.

---

## License

MIT License — see [LICENSE](LICENSE).
