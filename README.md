<!-- mcp-name: io.github.RIAEvangelist/roshi-live-chat-mcp -->

<p align="center">
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/">
    <img src="assets/roshi-live-chat-mcp-header.png" alt="Roshi's Live Chat MCP" width="100%" />
  </a>
</p>

<h1 align="center">Roshi's Live Chat MCP</h1>

<p align="center">
  <strong>100% local multi-person &amp; multi-AI bidirectional live voice + talking-head video chat studio — persistent NVIDIA Nemotron-3-Diarization streaming, hardware Windows AEC, controllable Shared-Mic / Multi-Mic / Hybrid / LAN QR rooms, and 3-tier AI lip-sync video.</strong>
</p>

<p align="center">
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/">Documentation Site</a> ·
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/setup.html">Setup &amp; Hardware</a> ·
  <a href="https://riaevangelist.github.io/roshi-live-chat-mcp/tools.html">MCP Tools &amp; CLI</a> ·
  <a href="https://github.com/RIAEvangelist/roshi-live-chat-mcp">GitHub Repository</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.1.0-d4a853?style=flat-square" alt="Version" />
  <img src="https://img.shields.io/badge/python-%3E%3D3.10-38bdf8?style=flat-square" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/MCP-2.x-08101c?style=flat-square" alt="MCP" />
  <img src="https://img.shields.io/badge/hosts-Hermes%20%7C%20Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20VS%20Code-34d399?style=flat-square" alt="Hosts" />
  <img src="https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-64748b?style=flat-square" alt="Platforms" />
  <img src="https://img.shields.io/badge/license-MIT-d4a853?style=flat-square" alt="License" />
</p>

> **100% Local-First Architecture:** `roshi-live-chat-mcp` is designed to be **installed and run locally on your own machine, device, or private server** — never a cloud SaaS. All live audio, NVIDIA Nemotron streaming diarization, talking-head video, voices, and SHA-256 SQLite FTS5 room transcripts stay strictly on hardware you control. Optional Intranet (LAN) multi-device QR join is opt-in only with Bearer + `HttpOnly` cookie authentication.

---

## Why Roshi's Live Chat MCP?

- **Persistent Warm NVIDIA Nemotron ASR + Diarization**: Keeps one warm `NeMo-Speech.cpp` (`nemo_speech_asr_c.dll`) GPU worker loaded with `nemotron-3.5-asr-streaming-0.6b` + `Nemotron-3-Diarization` — zero per-turn cold reloads, real-time streaming captions, word timestamps, and per-speaker cluster attribution.
- **Hardware Acoustic Echo Cancellation (AEC)**: Native Windows Voice Capture DSP (`SINGLE_CHANNEL_AEC` source mode + silent WASAPI reference) keeps the room microphone continuously open while AI speaks — enabling natural full-duplex conversation and `<20 ms` human barge-in auto-mute.
- **Controllable Multi-Person Room Modes**:
  1. **Shared Mic + Diarization (`shared_mic_diarized`)**: Multiple humans around one central computer mic separated live by Nemotron-3-Diarization with 1-click speaker naming.
  2. **Multi-Mic Per Person (`multi_mic_per_person`)**: Connect multiple USB/Bluetooth/lavalier microphones to one central computer and bind each mic 1-to-1 to a named participant & role (zero crosstalk confusion — ideal for moderated or supervised multi-person sessions).
  3. **Hybrid + LAN Multi-Device QR (`hybrid`)**: Combine the central AEC room mic, dedicated per-person mics, AND phones/tablets/laptops joining over private LAN via `/join` offline QR code.
- **3-Tier Real-Time AI Talking-Head Video**: Reuses the 3-tier lip-sync architecture from `roshi-google-meet-mcp` (Tier 1 0-MB-VRAM Canvas2D viseme + blinks + ear-perk, Tier 2 Intel iGPU/NPU OpenVINO LivePortrait ONNX, Tier 3 RTX GPU neural lip-sync) so you **see** every AI participant speaking in the room.
- **Dual AI Reply Engine**: Instant sub-second local conversational Voice Brain (warm OpenVINO iGPU/NPU or `roshi-model-manager-mcp` LLM with 0% RTX conflict) **plus** seamless attachment for Antigravity, Hermes, OpenClaw, Codex, Claude Code, and `roshi-agent-board-mcp` threads.
- **SHA-256 Verified SQLite FTS5 Vault**: Non-destructive speaker relabeling (`raw_diar_cluster` and `raw_text` preserved), full-text search across every room, and one-click SHA-256 verified Markdown / JSON / SRT / manifest exports.

## Quick Start

```bash
# Run as an MCP server (Antigravity, Hermes, Claude Code, Codex, VS Code)
python bootstrap_mcp.py

# Or use the standalone CLI directly
roshi-live-chat-cli doctor
roshi-live-chat-cli devices
roshi-live-chat-cli hosting start
```

Open **Roshi's Live Chat Studio** at `https://roshi.livechat.local/` (registered on-demand with `roshi-server-manager-mcp` at `https://roshi.servers.local/`).
