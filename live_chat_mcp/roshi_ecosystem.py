"""Zero-dependency Roshi / TWiN ecosystem discovery & sibling MCP integration for Live Chat MCP.

Integrates cleanly with:
  - `roshi-server-manager-mcp` (https://roshi.servers.local) — registers `roshi-live-chat-mcp`
    at `https://roshi.livechat.local` (`port=8814`, `auto_start=False`).
  - `roshi-model-manager-mcp` (https://roshi.models.local) & `roshi-environment-mcp`
    (https://roshi.env.local) — coordinates shared GPU VRAM leases and local LLM voice brain discovery.
  - `roshi-speech-mcp` (https://roshi.speech.local) — fast Kokoro-82M / Magpie / Qwen3-TTS synthesis
    for AI replies and concise spoken notifications.
  - `roshi-transcription-mcp` (https://roshi.transcription.local) — optional court-reporter PDF/DOCX/MD
    export handoff for archived room recordings.
  - `roshi-agent-board-mcp` (https://roshi.board.local) — live room event broadcasting & multi-AI
    coordination across Antigravity, Hermes, Codex, and Claude Code threads.
"""

from __future__ import annotations

import json
import os
import socket
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from . import CANONICAL_HOSTNAME, CANONICAL_URL, DEFAULT_DASHBOARD_PORT, SERVICE_ID, SERVICE_NAME

SERVER_MANAGER_URL = os.environ.get("ROSHI_SERVER_MANAGER_URL", "https://roshi.servers.local").rstrip("/")
MODEL_MANAGER_URL = os.environ.get("ROSHI_MODEL_MANAGER_URL", "https://roshi.models.local").rstrip("/")
SPEECH_DAEMON_URL = os.environ.get("ROSHI_SPEECH_DAEMON_URL", "https://roshi.speech.local").rstrip("/")
AGENT_BOARD_URL = os.environ.get("ROSHI_AGENT_BOARD_URL", "https://roshi.board.local").rstrip("/")
ENVIRONMENT_URL = os.environ.get("ROSHI_ENVIRONMENT_URL", "https://roshi.env.local").rstrip("/")
TRANSCRIPTION_URL = os.environ.get("ROSHI_TRANSCRIPTION_URL", "https://roshi.transcription.local").rstrip("/")

ROSHI_LOCAL_CA_PATH = Path.home() / ".roshi-server-manager-mcp" / "certs" / "roshi-local-ca.crt"

_INTERNAL_FALLBACK_PORTS: dict[str, int] = {
    "roshi.servers.local": 8790,
    "roshi.models.local": 8780,
    "roshi.board.local": 8785,
    "roshi.speech.local": 8765,
    "roshi.env.local": 8795,
    "roshi.livechat.local": DEFAULT_DASHBOARD_PORT,
}

_LOCAL_OPENER_CACHE: tuple[float | None, urllib.request.OpenerDirector] | None = None


def _build_local_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if ROSHI_LOCAL_CA_PATH.exists():
        try:
            ctx.load_verify_locations(cafile=str(ROSHI_LOCAL_CA_PATH))
        except Exception:
            pass
    return ctx


def get_local_opener() -> urllib.request.OpenerDirector:
    global _LOCAL_OPENER_CACHE
    try:
        mtime: float | None = ROSHI_LOCAL_CA_PATH.stat().st_mtime if ROSHI_LOCAL_CA_PATH.exists() else None
    except OSError:
        mtime = None
    if _LOCAL_OPENER_CACHE is None or _LOCAL_OPENER_CACHE[0] != mtime:
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=_build_local_ssl_context()),
        )
        _LOCAL_OPENER_CACHE = (mtime, opener)
    return _LOCAL_OPENER_CACHE[1]


def _fallback_loopback_url(url: str) -> str | None:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in _INTERNAL_FALLBACK_PORTS:
        return None
    port = _INTERNAL_FALLBACK_PORTS[host]
    path = parsed.path or ""
    query = f"?{parsed.query}" if parsed.query else ""
    return f"http://127.0.0.1:{port}{path}{query}"


def _http_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 0.8,
) -> dict[str, Any] | None:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    opener = get_local_opener()
    urls = [url]
    fallback = _fallback_loopback_url(url)
    if fallback:
        urls.append(fallback)
    for target in urls:
        req = urllib.request.Request(target, data=data, headers=headers, method=method)
        try:
            with opener.open(req, timeout=timeout) as resp:
                if 200 <= resp.status < 300:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw) if raw.strip() else {"status": "ok"}
        except Exception:
            continue
    return None


def _http_bytes(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 20.0,
) -> tuple[bytes | None, str]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    opener = get_local_opener()
    urls = [url]
    fallback = _fallback_loopback_url(url)
    if fallback:
        urls.append(fallback)
    for target in urls:
        req = urllib.request.Request(target, data=data, headers=headers, method=method)
        try:
            with opener.open(req, timeout=timeout) as resp:
                if 200 <= resp.status < 300:
                    ctype = resp.headers.get("Content-Type", "application/octet-stream")
                    return resp.read(), ctype
        except Exception:
            continue
    return None, ""


def is_server_manager_running() -> bool:
    res = _http_json("GET", f"{SERVER_MANAGER_URL}/api/v1/health", timeout=0.45)
    return bool(isinstance(res, dict) and res.get("status") == "ok")


def is_model_manager_running() -> bool:
    res = _http_json("GET", f"{MODEL_MANAGER_URL}/api/v1/health", timeout=0.45)
    return bool(isinstance(res, dict) and res.get("status") == "ok")


def is_environment_running() -> bool:
    res = _http_json("GET", f"{ENVIRONMENT_URL}/api/v1/health", timeout=0.45)
    return bool(isinstance(res, dict) and res.get("status") == "ok")


def is_agent_board_running() -> bool:
    res = _http_json("GET", f"{AGENT_BOARD_URL}/api/health", timeout=0.45)
    return bool(isinstance(res, dict) and (res.get("status") == "ok" or res.get("ok") is True))


def is_speech_daemon_running() -> bool:
    res = _http_json("GET", f"{SPEECH_DAEMON_URL}/health", timeout=0.45)
    return bool(isinstance(res, dict) and (res.get("status") == "ok" or res.get("ok") is True))


def get_model_manager_vram_status() -> dict[str, Any]:
    for url in (f"{MODEL_MANAGER_URL}/api/v1/running", f"{ENVIRONMENT_URL}/api/v1/models/status"):
        res = _http_json("GET", url, timeout=0.7)
        if isinstance(res, dict):
            return {"online": True, "data": res}
    return {"online": False, "data": {}}


def query_model_manager_llm(
    messages: list[dict[str, str]],
    *,
    max_tokens: int = 80,
    temperature: float = 0.6,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Query an already-running local OpenAI-compatible LLM discovered via Model Manager."""
    status = get_model_manager_vram_status()
    if not status.get("online"):
        return {"ok": False, "error": "Roshi Model Manager is offline."}
    data = status.get("data") or {}
    instances = data.get("instances") or data.get("running") or []
    if not isinstance(instances, list):
        return {"ok": False, "error": "No running LLM instances found."}
    for inst in instances:
        if not isinstance(inst, dict):
            continue
        endpoint = str(inst.get("endpoint") or inst.get("base_url") or "").strip().rstrip("/")
        model_id = str(inst.get("model_id") or inst.get("model") or inst.get("name") or "").strip()
        task_type = str(inst.get("task") or inst.get("kind") or "").lower()
        if not endpoint or (task_type and task_type not in ("llm", "chat", "text", "vlm")):
            continue
        chat_url = endpoint if endpoint.endswith("/chat/completions") else f"{endpoint}/v1/chat/completions"
        if "/v1/v1/" in chat_url:
            chat_url = chat_url.replace("/v1/v1/", "/v1/")
        payload = {
            "model": model_id or "local",
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }
        res = _http_json("POST", chat_url, payload, timeout=timeout)
        if isinstance(res, dict) and res.get("choices"):
            try:
                content = str(res["choices"][0]["message"]["content"]).strip()
                if content:
                    return {"ok": True, "reply": content, "model": model_id, "source": "model_manager"}
            except Exception:
                pass
    return {"ok": False, "error": "No active chat LLM endpoint in Model Manager."}


def synthesize_via_speech_daemon(
    text: str,
    *,
    voice_profile: str = "",
    output_path: Path,
    audio_format: str = "wav",
    speed: float = 1.0,
    tts_engine: str = "auto",
    kokoro_voice: str = "af_heart",
    magpie_voice: str = "Aria",
    language_code: str = "en-US",
) -> dict[str, Any]:
    """Synthesize speech locally via `roshi-speech-mcp` (`https://roshi.speech.local/`).

    Supports:
      - `kokoro` / `fast`: Kokoro-82M ONNX (~80-250ms warm, 0% RTX GPU load)
      - `magpie`: NVIDIA Magpie TTS 357M via NeMo-Speech.cpp
      - `qwen3` / `quality`: Qwen3-TTS GPU expressive/cloned voice profile
      - `auto`: Uses locked `voice_profile` via `/generate`, falling back cleanly to fast Kokoro
    """
    clean_text = (text or "").strip()
    if not clean_text:
        return {"ok": False, "error": "Text is empty."}
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    engine = str(tts_engine or "auto").strip().lower()

    if engine in ("kokoro", "fast"):
        payload: dict[str, Any] = {
            "model": "kokoro",
            "engine": "kokoro",
            "input": clean_text,
            "voice": str(kokoro_voice or "af_heart"),
            "response_format": audio_format,
            "speed": float(speed),
        }
        raw, ctype = _http_bytes("POST", f"{SPEECH_DAEMON_URL}/v1/audio/speech", payload, timeout=18.0)
        if raw and len(raw) > 256:
            output_path.write_bytes(raw)
            return {
                "ok": True,
                "audio_path": str(output_path),
                "content_type": ctype or f"audio/{audio_format}",
                "engine": "kokoro",
                "bytes": len(raw),
            }

    if engine == "magpie":
        payload = {
            "text": clean_text,
            "profile": "magpie",
            "voice": str(magpie_voice or "Aria"),
            "language_code": language_code,
            "output_path": str(output_path),
            "audio_format": audio_format,
            "speed": float(speed),
            "play": False,
        }
        res = _http_json("POST", f"{SPEECH_DAEMON_URL}/generate", payload, timeout=25.0)
        if isinstance(res, dict) and res.get("status") in ("ok", "generated") and output_path.is_file():
            return {
                "ok": True,
                "audio_path": str(output_path),
                "content_type": f"audio/{audio_format}",
                "engine": "magpie",
                "bytes": output_path.stat().st_size,
            }

    if voice_profile and engine in ("auto", "qwen3", "quality"):
        payload = {
            "text": clean_text,
            "voice_profile": voice_profile,
            "output_path": str(output_path),
            "audio_format": audio_format,
            "speed": float(speed),
            "play": False,
        }
        res = _http_json("POST", f"{SPEECH_DAEMON_URL}/generate", payload, timeout=35.0)
        if isinstance(res, dict) and res.get("status") in ("ok", "generated"):
            gen_path = Path(str(res.get("output_path") or output_path))
            if gen_path.is_file():
                if gen_path.resolve() != output_path.resolve():
                    output_path.write_bytes(gen_path.read_bytes())
                return {
                    "ok": True,
                    "audio_path": str(output_path),
                    "content_type": f"audio/{audio_format}",
                    "engine": str(res.get("engine") or "voice_profile"),
                    "bytes": output_path.stat().st_size,
                }

    # OpenAI-compatible speech endpoint fallback (Kokoro tts-1)
    fallback_payload: dict[str, Any] = {
        "model": "tts-1",
        "input": clean_text,
        "voice": str(kokoro_voice or "af_heart"),
        "response_format": audio_format,
        "speed": float(speed),
    }
    raw, ctype = _http_bytes("POST", f"{SPEECH_DAEMON_URL}/v1/audio/speech", fallback_payload, timeout=25.0)
    if raw and len(raw) > 256:
        output_path.write_bytes(raw)
        return {
            "ok": True,
            "audio_path": str(output_path),
            "content_type": ctype or f"audio/{audio_format}",
            "engine": "kokoro",
            "bytes": len(raw),
        }

    return {
        "ok": False,
        "error": f"roshi-speech-mcp daemon not reachable at {SPEECH_DAEMON_URL}.",
    }


def notify_via_speech_daemon(message: str, *, event_type: str = "attention", title: str = SERVICE_NAME) -> bool:
    res = _http_json(
        "POST",
        f"{SPEECH_DAEMON_URL}/notify",
        {"event_type": event_type, "message": message, "title": title},
        timeout=1.2,
    )
    return bool(isinstance(res, dict))


def publish_agent_board_event(
    *,
    channel: str = "general",
    subject: str,
    body: str,
    sender_id: str = SERVICE_ID,
    metadata: dict[str, Any] | None = None,
) -> bool:
    payload: dict[str, Any] = {
        "scope": "channel",
        "channel": channel,
        "sender_id": sender_id,
        "subject": subject,
        "body": body,
    }
    if metadata:
        payload["metadata"] = metadata
    res = _http_json("POST", f"{AGENT_BOARD_URL}/api/messages", payload, timeout=0.9)
    return bool(isinstance(res, dict))


def _resolve_managed_launch_spec(port: int) -> dict[str, Any]:
    repo_root = Path(__file__).resolve().parent.parent
    py_exe = sys.executable
    extra_env: dict[str, str] = {}
    try:
        from .process_identity import ensure_branded_launcher

        logo_png = repo_root / "assets" / "logo.png"
        venv_dir = Path(sys.executable).resolve().parent.parent
        branded_exe, extra = ensure_branded_launcher(
            plugin_id=SERVICE_ID,
            display_name=SERVICE_NAME,
            venv_dir=venv_dir,
            logo_png_path=logo_png if logo_png.is_file() else None,
        )
        if branded_exe.is_file():
            py_exe = str(branded_exe)
            extra_env.update(extra)
    except Exception:
        pass
    return {
        "command": py_exe,
        "args": ["-m", "live_chat_mcp.cli", "hosting", "serve", "--port", str(int(port))],
        "cwd": str(repo_root),
        "env": {"PYTHONPATH": str(repo_root), **extra_env},
    }


def register_with_server_manager(
    *,
    port: int = DEFAULT_DASHBOARD_PORT,
    expected_exposure: str = "local_only",
    local_hostname: str = CANONICAL_HOSTNAME,
) -> dict[str, Any]:
    canonical_url = f"https://{local_hostname}"
    if not is_server_manager_running():
        return {"registered": False, "reason": "server_manager_offline", "url": canonical_url}
    launch = _resolve_managed_launch_spec(int(port))
    payload: dict[str, Any] = {
        "server_id": SERVICE_ID,
        "name": SERVICE_NAME,
        "blurb": (
            "100% local multi-person & multi-AI bidirectional live voice + video chat studio — "
            "streaming NVIDIA Nemotron-3-Diarization, hardware AEC, multi-mic & LAN QR join, and 3-tier AI talking-head video."
        ),
        "local_hostname": local_hostname,
        "port": int(port),
        "bind_host": "127.0.0.1",
        "expected_exposure": expected_exposure,
        "category": "communications",
        "avatar_kind": "preset",
        "avatar_value": "voice-chat",
        "health_url": f"{canonical_url}/api/v1/health",
        "command": launch["command"],
        "args": launch["args"],
        "cwd": launch["cwd"],
        "env": launch["env"],
        "tags": [
            "roshi-mcp",
            "twin",
            "live-chat",
            "nemotron",
            "diarization",
            "aec",
            "multi-mic",
            "lipsync",
            "voice",
            "on-demand-wake",
        ],
        "managed": True,
        "auto_start": False,
        "auto_restart": False,
        "allow_port_conflict": True,
    }
    res = _http_json("POST", f"{SERVER_MANAGER_URL}/api/v1/servers", payload, timeout=1.5)
    if isinstance(res, dict) and (res.get("status") == "ok" or res.get("ok") is True or res.get("server")):
        return {"registered": True, "url": canonical_url, "server": res}
    return {"registered": False, "reason": "register_failed", "response": res}


def ensure_service_started_via_server_manager(port: int = DEFAULT_DASHBOARD_PORT) -> dict[str, Any]:
    if not is_server_manager_running():
        return {"ok": False, "reason": "server_manager_offline"}
    register_with_server_manager(port=port)
    res = _http_json("POST", f"{SERVER_MANAGER_URL}/api/v1/servers/{SERVICE_ID}/start", {}, timeout=3.0)
    return {"ok": isinstance(res, dict), "response": res}


def ensure_canonical_hostname_viable(
    *,
    hostname: str = CANONICAL_HOSTNAME,
    port: int = DEFAULT_DASHBOARD_PORT,
    auto_register: bool = True,
) -> dict[str, Any]:
    if auto_register:
        register_with_server_manager(port=port, local_hostname=hostname)
    dns_ips: list[str] = []
    try:
        for info in socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM):
            ip = str(info[4][0])
            if ip not in dns_ips:
                dns_ips.append(ip)
    except OSError:
        pass
    https_ok = False
    https_error = ""
    try:
        opener = get_local_opener()
        req = urllib.request.Request(f"https://{hostname}/api/v1/health", method="GET")
        with opener.open(req, timeout=1.8) as resp:
            https_ok = 200 <= resp.status < 300
    except Exception as exc:
        https_error = str(exc)
    return {
        "viable": bool(dns_ips and https_ok),
        "hostname": hostname,
        "canonical_url": f"https://{hostname}/",
        "dns_ips": dns_ips,
        "https_ok": https_ok,
        "https_error": https_error,
    }


def ecosystem_status() -> dict[str, Any]:
    return {
        "canonical_url": f"{CANONICAL_URL}/",
        "server_manager": {"url": f"{SERVER_MANAGER_URL}/", "online": is_server_manager_running()},
        "model_manager": {"url": f"{MODEL_MANAGER_URL}/", "online": is_model_manager_running()},
        "environment": {"url": f"{ENVIRONMENT_URL}/", "online": is_environment_running()},
        "agent_board": {"url": f"{AGENT_BOARD_URL}/", "online": is_agent_board_running()},
        "speech_daemon": {"url": f"{SPEECH_DAEMON_URL}/", "online": is_speech_daemon_running()},
    }
