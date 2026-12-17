"""Configuration and unified OS-native TWiN/Roshi storage paths for Roshi's Live Chat MCP.

Storage Standard (`TWiN/Roshi-MCP`):
  - Windows: `%LOCALAPPDATA%\\TWiN\\Roshi-MCP\\live-chat\\` (`state/`, `vault/`, `exports/`, `logs/`)
  - macOS:   `~/Library/Application Support/TWiN/Roshi-MCP/live-chat/`
  - Linux:   `${XDG_DATA_HOME:-~/.local/share}/TWiN/Roshi-MCP/live-chat/`
  - Shared:  `<root>/shared/` (`speaker_rosters.json`, `privacy_patterns.json`, `hf_auth.json`)
  - Overridable via `TWIN_ROSHI_HOME` or `ROSHI_LIVE_CHAT_HOME`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from . import CANONICAL_HOSTNAME, DEFAULT_DASHBOARD_PORT, DEFAULT_MCP_HTTP_PORT


def get_twin_roshi_root() -> Path:
    """Return the unified OS-native TWiN/Roshi-MCP shared storage root."""
    override = os.environ.get("TWIN_ROSHI_HOME", "").strip()
    if override:
        return Path(os.path.expanduser(override)).resolve()
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return (Path(local_app) / "TWiN" / "Roshi-MCP").resolve()
    if sys.platform == "darwin":
        return (Path.home() / "Library" / "Application Support" / "TWiN" / "Roshi-MCP").resolve()
    xdg = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return (Path(xdg) / "TWiN" / "Roshi-MCP").resolve()


def get_shared_dir() -> Path:
    """Return `<TWiN/Roshi-MCP>/shared/` for cross-MCP user preferences."""
    return get_twin_roshi_root() / "shared"


def get_service_root() -> Path:
    """Return the isolated Live Chat service root under `<TWiN/Roshi-MCP>/live-chat/`."""
    override = os.environ.get("ROSHI_LIVE_CHAT_HOME", "").strip()
    if override:
        return Path(os.path.expanduser(override)).resolve()
    return get_twin_roshi_root() / "live-chat"


def get_default_config_dir() -> Path:
    override = os.environ.get("ROSHI_LIVE_CHAT_CONFIG_DIR", "").strip()
    if override:
        return Path(os.path.expanduser(override)).resolve()
    return get_service_root() / "state"


def get_default_vault_dir() -> Path:
    override = os.environ.get("ROSHI_LIVE_CHAT_VAULT_DIR", "").strip()
    if override:
        return Path(os.path.expanduser(override)).resolve()
    return get_service_root() / "vault"


def get_default_avatars_dir() -> Path:
    return get_default_vault_dir() / "avatars"


def get_default_audio_dir() -> Path:
    return get_default_vault_dir() / "audio"


def get_default_exports_dir() -> Path:
    override = os.environ.get("ROSHI_LIVE_CHAT_EXPORTS_DIR", "").strip()
    if override:
        return Path(os.path.expanduser(override)).resolve()
    return get_service_root() / "exports"


def get_default_logs_dir() -> Path:
    override = os.environ.get("ROSHI_LIVE_CHAT_LOGS_DIR", "").strip()
    if override:
        return Path(os.path.expanduser(override)).resolve()
    return get_service_root() / "logs"


def get_google_meet_service_root() -> Path:
    """Return sibling Google Meet MCP storage root (for sharing prepared AI avatars/identities)."""
    return get_twin_roshi_root() / "google-meet"


def get_lipsync_cache_dir() -> Path:
    """Prefer shared local lip-sync/OpenVINO venv cache (avoids duplicating GBs of weights)."""
    override = os.environ.get("ROSHI_LIVE_CHAT_LIPSYNC_DIR", "").strip()
    if override:
        return Path(os.path.expanduser(override)).resolve()
    shared_meet_cache = (Path.home() / ".cache" / "roshi-google-meet-mcp" / "lipsync").resolve()
    if shared_meet_cache.exists():
        return shared_meet_cache
    return (Path.home() / ".cache" / "roshi-live-chat-mcp" / "lipsync").resolve()


def discover_nemo_speech_paths() -> dict[str, str]:
    """Locate local NVIDIA NeMo-Speech.cpp runtime DLL/CLI and Nemotron ASR/Diarization/Magpie GGUF models."""
    env_runtime = os.environ.get("ROSHI_NEMO_SPEECH_RUNTIME", "").strip()
    candidates: list[Path] = []
    if env_runtime:
        candidates.append(Path(os.path.expanduser(env_runtime)))
    if sys.platform == "win32":
        local_app = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        candidates.extend(
            [
                local_app / "Programs" / "NeMoSpeech",
                local_app / "NeMoSpeech",
                Path.home() / ".local" / "share" / "NeMoSpeech",
            ]
        )
    else:
        candidates.extend(
            [
                Path.home() / ".local" / "share" / "NeMoSpeech",
                Path("/usr/local"),
                Path("/opt/NeMoSpeech"),
            ]
        )

    runtime_dir = ""
    c_lib_path = ""
    lib_name = (
        "nemo_speech_asr_c.dll"
        if sys.platform == "win32"
        else ("libnemo_speech_asr_c.dylib" if sys.platform == "darwin" else "libnemo_speech_asr_c.so")
    )
    for cand in candidates:
        for sub in (cand / "bin" / lib_name, cand / "lib" / lib_name, cand / lib_name):
            if sub.is_file():
                runtime_dir = str(cand.resolve())
                c_lib_path = str(sub.resolve())
                break
        if c_lib_path:
            break

    model_roots: list[Path] = []
    env_models = os.environ.get("ROSHI_NEMO_SPEECH_MODELS", "").strip()
    if env_models:
        model_roots.append(Path(os.path.expanduser(env_models)))
    if sys.platform == "win32":
        local_app = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        model_roots.append(local_app / "NeMoSpeech" / "models")
    model_roots.extend(
        [
            Path.home() / ".cache" / "NeMoSpeech" / "models",
            Path.home() / "RoshiModels" / "asr",
        ]
    )

    asr_model = os.environ.get("ROSHI_NEMOTRON_ASR_MODEL", "").strip()
    diar_model = os.environ.get("ROSHI_NEMOTRON_DIAR_MODEL", "").strip()
    magpie_model = ""
    magpie_codec = ""
    magpie_tokenizer = ""

    for root in model_roots:
        if not root.is_dir():
            continue
        if not asr_model:
            for pat in ("*nemotron*asr*streaming*.gguf", "*nemotron*asr*.gguf", "*parakeet*.gguf"):
                hits = sorted(root.rglob(pat))
                if hits:
                    asr_model = str(hits[0].resolve())
                    break
        if not diar_model:
            for pat in ("*Nemotron*Diarization*.gguf", "*diarization*.gguf", "*sortformer*.gguf"):
                hits = sorted(root.rglob(pat))
                if hits:
                    diar_model = str(hits[0].resolve())
                    break
        if not magpie_model:
            hits = sorted(root.rglob("*magpie*.gguf"))
            if hits:
                magpie_model = str(hits[0].resolve())
                tok = hits[0].parent / "tokenizer"
                if tok.is_dir():
                    magpie_tokenizer = str(tok.resolve())
        if not magpie_codec:
            hits = sorted(root.rglob("*nano_codec*.gguf"))
            if hits:
                magpie_codec = str(hits[0].resolve())

    return {
        "runtime_dir": runtime_dir,
        "c_lib_path": c_lib_path,
        "asr_model": asr_model,
        "diar_model": diar_model,
        "magpie_model": magpie_model,
        "magpie_codec": magpie_codec,
        "magpie_tokenizer": magpie_tokenizer,
        "ready": bool(c_lib_path and asr_model and diar_model),
    }


DEFAULT_PORT = int(os.environ.get("ROSHI_LIVE_CHAT_PORT") or DEFAULT_DASHBOARD_PORT)
DEFAULT_MCP_PORT = int(os.environ.get("ROSHI_LIVE_CHAT_MCP_PORT") or DEFAULT_MCP_HTTP_PORT)
DEFAULT_HOSTNAME = CANONICAL_HOSTNAME


def ensure_private_dir(path: Path) -> Path:
    """Create directory if needed and tighten permissions on POSIX (0700)."""
    resolved = Path(path).expanduser().resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(resolved, 0o700)
        except OSError:
            pass
    return resolved


def tighten_file_permissions(path: Path) -> None:
    """Restrict file permissions to owner-only (0600) on POSIX."""
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


def mask_secret(value: str | None) -> str:
    """Return a safe masked preview of a token or secret (never leaks raw value)."""
    clean = str(value or "").strip()
    if not clean:
        return ""
    if len(clean) <= 10:
        return f"{clean[:3]}...****"
    return f"{clean[:6]}...{clean[-4:]}"
