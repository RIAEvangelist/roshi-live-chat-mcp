"""Roshi's Live Chat MCP — 100% local multi-person, multi-AI bidirectional live voice & video chat studio.

Combines:
  - Persistent warm NVIDIA NeMo-Speech.cpp streaming ASR + Nemotron-3-Diarization (multi-speaker live tags)
  - Hardware Acoustic Echo Cancellation (Windows Voice Capture DSP SINGLE_CHANNEL_AEC) for full-duplex mic
  - Controllable Room Modes: Shared Mic + Nemotron Diarization, Multi-Mic Per Person (USB/BT/LAN), or Hybrid
  - 3-Tier Real-Time AI Talking-Head Video (Canvas2D 0-VRAM / Intel iGPU-NPU LivePortrait ONNX / RTX GPU)
  - Dual AI Reply Engine: Instant local OpenVINO / Model-Manager Voice Brain + MCP / Agent Board threads
  - Multi-Device LAN/Intranet Join via Offline QR + single-label mDNS + browser mic/video companion (`/join`)
  - SHA-256 verified SQLite FTS5 transcript vault + one-click Roshi Transcription MCP export
"""

from __future__ import annotations

__version__ = "0.1.0"
VERSION = __version__

SERVICE_ID = "roshi-live-chat-mcp"
SERVICE_NAME = "Roshi's Live Chat MCP"
STUDIO_NAME = "Roshi's Live Chat Studio"
CANONICAL_HOSTNAME = "roshi.livechat.local"
CANONICAL_URL = f"https://{CANONICAL_HOSTNAME}"
DEFAULT_DASHBOARD_PORT = 8814
DEFAULT_MCP_HTTP_PORT = 8864

ROOM_AUDIO_MODES: tuple[str, ...] = (
    "shared_mic_diarized",
    "multi_mic_per_person",
    "hybrid",
)

AI_PARTICIPATION_MODES: tuple[str, ...] = (
    "listen_and_transcribe",
    "whisper_approval",
    "wake_word_or_direct",
    "live_conversational",
)

VOICE_BRAIN_MODES: tuple[str, ...] = (
    "both",
    "local_brain",
    "mcp_agent_only",
    "off",
)

VIDEO_MODES: tuple[str, ...] = (
    "auto",
    "discrete_gpu",
    "igpu_npu",
    "no_gpu",
    "neural_lipsync",
    "portrait_viseme",
    "camera_off",
)

VIDEO_TIERS: tuple[str, ...] = (
    "tier1_no_gpu",
    "tier2_igpu_npu",
    "tier3_discrete_gpu",
    "camera_off",
)

LIPSYNC_BACKENDS: tuple[str, ...] = (
    "liveportrait_onnx",
    "wav2lip_onnx",
    "musetalk",
    "faster_liveportrait",
    "ditto",
    "portrait_viseme",
)

TTS_ENGINES: tuple[str, ...] = (
    "auto",
    "kokoro",
    "magpie",
    "qwen3",
    "instant",
)

PARTICIPANT_ROLES: tuple[str, ...] = (
    "host",
    "participant",
    "moderator",
    "supervisor",
    "observer",
    "ai",
)
