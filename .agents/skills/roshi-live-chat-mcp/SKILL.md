---
name: roshi-live-chat-mcp
description: 100% local multi-person & multi-AI bidirectional live voice and talking-head video chat studio (`https://roshi.livechat.local/`) powered by persistent streaming NVIDIA Nemotron-3-Diarization, Windows Voice Capture DSP hardware AEC, controllable Shared-Mic / Multi-Mic Per Person / Hybrid / LAN QR rooms, 3-tier AI lip-sync video, and dual local Voice Brain + MCP/Agent Board control. Use when running live multi-speaker voice conversations, moderated/supervised multi-mic rooms, real-time diarized transcription, or bidirectional voice+video chat with local AIs.
---

# Roshi's Live Chat MCP

**100% local multi-person & multi-AI bidirectional live voice + talking-head video chat studio** (`https://roshi.livechat.local/`, port `8814`) built for **Hermes**, **OpenClaw**, **Antigravity**, **Codex**, **Claude Code**, **VS Code**, and standalone scripts.

## 1. Preflight & Audio Devices
- Run `live_chat_doctor()` to verify local NVIDIA `NeMo-Speech.cpp` (`nemo_speech_asr_c.dll`), `nemotron-3.5-asr-streaming-0.6b.q8_0.gguf`, `Nemotron-3-Diarization.q8_0.gguf`, Windows Hardware AEC (`SINGLE_CHANNEL_AEC`), local microphones, `roshi-speech-mcp`, 3-tier lip-sync, and OpenVINO iGPU/NPU Voice Brain.
- Run `list_local_audio_devices()` to see all connected USB, Bluetooth, lavalier, and room microphones for per-person multi-mic binding.

## 2. Controllable Multi-Person Room Modes
Create or live-switch rooms anytime (`create_room` / `update_room_controls`):
- **`audio_mode`**:
  - `shared_mic_diarized`: One central room mic with Windows Hardware AEC + live NVIDIA Nemotron-3-Diarization separating multiple speakers automatically.
  - `multi_mic_per_person`: Dedicated physical microphones bound 1-to-1 per human participant on the central computer (ideal for moderated/supervised multi-person tables with crisp zero-crosstalk speaker attribution).
  - `hybrid` *(default)*: Central AEC diarized room mic + dedicated per-person mics + multi-device LAN `/join` phones/laptops simultaneously in one unified timeline.
- **`ai_mode`**:
  - `listen_and_transcribe`: Silent real-time multi-person scribe (zero AI interruptions).
  - `whisper_approval`: AI drafts replies into the approval queue (`manage_speech_queue`).
  - `wake_word_or_direct`: AI responds only when addressed by name or messaged directly.
  - `live_conversational`: Full-duplex bidirectional voice with hardware AEC & instant `<20 ms` human barge-in auto-mute.
- **`voice_brain_mode`**: `both` *(default — warm OpenVINO iGPU/NPU or Model Manager LLM + external MCP/Agent Board threads)*, `local_brain`, `mcp_agent_only`, or `off`.
- **`radio_mode`**: Toggle `radio_mode=True` for a 10-second contextual speech-end silence fallback vs normal 800 ms pause.

## 3. Multi-AI Video Presence, Speaking & Barge-In
- Call `manage_ai_identities(action="sync_from_meet")` to reuse existing canonical AI portraits & voice profiles from `roshi-google-meet-mcp` immediately.
- Speak into the room with `speak_in_room(room_id=..., text=..., identity_id=..., tts_engine="auto"|"kokoro"|"magpie"|"qwen3", dry_run=True)` (pass `dry_run=False, confirm_speak=True` to speak immediately with synchronized 3-tier talking-head lip-sync video!).
- Interrupt active speech instantaneously with `stop_speaking(room_id=..., speech_id=...)`.
- Poll live diarized transcripts incrementally with `read_room_transcript(room_id=..., since_seq=...)`, rename diarization clusters with `relabel_speaker(room_id=..., diar_cluster="D0", new_name="...")`, search with `search_rooms(query=...)`, and export SHA-256 verified bundles with `export_room_bundle(room_id=...)`.

## 4. Multi-Device LAN Join & Ecosystem (`https://roshi.livechat.local/`)
- Default is strict `local_only` (`127.0.0.1`). Call `manage_hosting(action="enable_intranet")` to show an offline QR code + single-label mDNS link so phones/tablets/laptops on the private LAN can join via `/join` with their own mic and live room captions/audio.
- Open Studio anytime via `open_dashboard()` (`https://roshi.livechat.local/`, `auto_start=False`, registered on-demand with `roshi-server-manager-mcp` at `https://roshi.servers.local/`).
