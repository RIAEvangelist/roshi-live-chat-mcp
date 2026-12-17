"""Dual-Mode Live Conversational Voice Brain for Roshi's Live Chat MCP.

Supports instant sub-second multi-person conversational replies via:
  1. **Warm OpenVINO GenAI Worker** on Intel iGPU (`GPU.0`, ~410 ms/reply) or Intel AI Boost `NPU`
     (reusing `~/.cache/roshi-google-meet-mcp/lipsync/models/qwen25-1.5b-int4-ov`, 0% RTX GPU load so
     NVIDIA Nemotron ASR + Diarization has full RTX headroom!).
  2. **Roshi Model Manager (`https://roshi.models.local/`)** already-running local OpenAI-compatible LLM
     (automatic fallback when OpenVINO worker isn't installed or when user selects Model Manager).
  3. **Seamless MCP / Agent Board Thread Delegation**: any Antigravity, Hermes, Codex, or Claude Code
     thread can attach directly to a room, read diarized utterances, and speak back via `speak_in_room`.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from .config import get_lipsync_cache_dir
from .roshi_ecosystem import query_model_manager_llm

DEFAULT_OV_MODEL_ID = "OpenVINO/Qwen2.5-1.5B-Instruct-int4-ov"
DEFAULT_OV_MODEL_SUBDIR = "qwen25-1.5b-int4-ov"


def _clean_spoken_reply(raw: str, identity_name: str = "") -> str:
    txt = str(raw or "").strip()
    txt = re.sub(r"<\|[^|]+\|>", "", txt)
    txt = re.sub(r"[*_`#]+", "", txt)
    txt = re.sub(r"^(?:assistant|ai)\s*:\s*", "", txt, flags=re.IGNORECASE)
    if identity_name:
        short = identity_name.split("(")[0].strip()
        for nm in (identity_name.strip(), short):
            if nm:
                txt = re.sub(rf"^{re.escape(nm)}\s*:\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s+", " ", txt).strip()
    parts = re.split(r"(?<=[.!?])\s+", txt)
    if len(parts) > 2:
        txt = " ".join(parts[:2]).strip()
    if len(txt) > 260:
        cut = txt[:260].rsplit(" ", 1)[0].rstrip(",;:")
        txt = cut + ("." if not cut.endswith((".", "!", "?")) else "")
    return txt


def should_ai_respond(
    *,
    ai_mode: str,
    text: str,
    identity_names: list[str],
    is_direct_text: bool = False,
) -> bool:
    """Decide whether the room's AI brain should auto-reply or stage a reply for a human utterance."""
    mode = str(ai_mode or "live_conversational").strip().lower()
    if mode == "listen_and_transcribe":
        return False
    if mode in ("live_conversational", "whisper_approval"):
        return True
    if mode == "wake_word_or_direct":
        if is_direct_text:
            return True
        low = str(text or "").lower()
        for name in identity_names:
            token = str(name or "").split("(")[0].strip().lower()
            if token and re.search(rf"\b{re.escape(token)}\b", low):
                return True
        if re.search(r"\b(hey ai|assistant|computer)\b", low):
            return True
        return False
    return False


class LocalVoiceBrain:
    """Warm conversational reply engine backed by OpenVINO iGPU/NPU + Model Manager fallback."""

    def __init__(self, *, device: str = "GPU.0", cache_dir: Path | None = None) -> None:
        self.requested_device = str(device or "GPU.0").strip().upper()
        self.active_device = ""
        self.cache_dir = Path(cache_dir or get_lipsync_cache_dir())
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[str] | None = None
        self._ready_info: dict[str, Any] = {}
        self._error: str = ""

    def _venv_python(self) -> Path:
        root = self.cache_dir / "venv"
        return (root / "Scripts" / "python.exe") if sys.platform == "win32" else (root / "bin" / "python")

    def _ov_worker_script(self) -> Path | None:
        # Prefer local worker script; fall back to sibling Google Meet worker if present
        local = Path(__file__).resolve().parent / "voice_brain_worker.py"
        if local.is_file():
            return local
        return None

    def status(self) -> dict[str, Any]:
        venv_py = self._venv_python()
        model_dir = self.cache_dir / "models" / DEFAULT_OV_MODEL_SUBDIR
        with self._lock:
            running = bool(self._proc and self._proc.poll() is None)
            info = dict(self._ready_info) if running else {}
            err = self._error
        return {
            "openvino_venv_ready": venv_py.is_file(),
            "openvino_model_cached": (model_dir / "openvino_model.xml").is_file(),
            "worker_running": running,
            "active_device": self.active_device if running else "",
            "requested_device": self.requested_device,
            "worker_info": info,
            "error": err,
        }

    def start_openvino_worker(self, *, identity_name: str = "AI Assistant", system_prompt: str = "") -> dict[str, Any]:
        with self._lock:
            if self._proc and self._proc.poll() is None:
                return {"ok": True, **self._ready_info}
            venv_py = self._venv_python()
            worker = self._ov_worker_script()
            if not venv_py.is_file() or not worker:
                self._error = "OpenVINO venv not installed; will use Model Manager LLM if running."
                return {"ok": False, "error": self._error}
            model_dir = self.cache_dir / "models" / DEFAULT_OV_MODEL_SUBDIR
            cmd = [
                str(venv_py),
                str(worker),
                "--model-dir",
                str(model_dir),
                "--repo-id",
                DEFAULT_OV_MODEL_ID,
                "--device",
                self.requested_device,
                "--identity-name",
                identity_name,
            ]
            if system_prompt.strip():
                cmd.extend(["--system-prompt", system_prompt.strip()])
            env = dict(os.environ)
            for k in ("HTTP_PROXY", "HTTPS_PROXY", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
                env.pop(k, None)
            self._proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                bufsize=1,
                env=env,
            )
            ready_line = self._proc.stdout.readline().strip() if self._proc.stdout else ""
            if not ready_line:
                err = self._proc.stderr.read().strip()[-300:] if self._proc.stderr else "OpenVINO worker exited."
                self._error = err
                self._stop_unlocked()
                return {"ok": False, "error": err}
            try:
                ready = json.loads(ready_line)
            except Exception as exc:
                self._error = str(exc)
                self._stop_unlocked()
                return {"ok": False, "error": str(exc)}
            if not ready.get("ready"):
                self._error = str(ready.get("error") or "OpenVINO worker failed to load.")
                self._stop_unlocked()
                return {"ok": False, "error": self._error}
            self.active_device = str(ready.get("device") or self.requested_device)
            self._ready_info = ready
            self._error = ""
            return {"ok": True, **ready}

    def _stop_unlocked(self) -> None:
        proc = self._proc
        self._proc = None
        self._ready_info = {}
        self.active_device = ""
        if proc:
            try:
                if proc.stdin:
                    proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n")
                    proc.stdin.flush()
                proc.wait(timeout=2.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def stop(self) -> None:
        with self._lock:
            self._stop_unlocked()

    def generate_reply(
        self,
        *,
        speaker_name: str,
        speaker_role: str,
        text: str,
        recent_turns: list[dict[str, Any]],
        identity_name: str = "AI Assistant",
        system_prompt: str = "",
        prefer_openvino: bool = True,
    ) -> dict[str, Any]:
        """Generate a concise spoken reply using warm OpenVINO iGPU/NPU or Model Manager LLM."""
        t0 = time.perf_counter()

        # 1. Try warm OpenVINO iGPU/NPU worker (0% RTX GPU load, ~410 ms)
        if prefer_openvino and self._venv_python().is_file():
            with self._lock:
                alive = bool(self._proc and self._proc.poll() is None)
            if not alive:
                self.start_openvino_worker(identity_name=identity_name, system_prompt=system_prompt)
            with self._lock:
                proc = self._proc
                if proc and proc.poll() is None and proc.stdin and proc.stdout:
                    try:
                        req = {
                            "cmd": "chat",
                            "speaker": f"{speaker_name} ({speaker_role})" if speaker_role else speaker_name,
                            "text": text,
                        }
                        proc.stdin.write(json.dumps(req) + "\n")
                        proc.stdin.flush()
                        line = proc.stdout.readline().strip()
                        if line:
                            resp = json.loads(line)
                            if resp.get("ok") and resp.get("reply"):
                                return {
                                    "ok": True,
                                    "reply": _clean_spoken_reply(str(resp["reply"]), identity_name),
                                    "source": f"openvino:{self.active_device}",
                                    "llm_ms": int(resp.get("llm_ms") or round((time.perf_counter() - t0) * 1000)),
                                }
                    except Exception:
                        pass

        # 2. Fallback to any running local LLM via Roshi Model Manager (https://roshi.models.local/)
        sys_text = system_prompt.strip() or (
            f"You are {identity_name}, a warm, concise AI participant in a multi-person live voice chat room. "
            "Multiple humans may speak; each line shows their name and role. "
            "Respond naturally in 1-2 short spoken sentences (under 30 words), with no markdown or emojis."
        )
        msgs: list[dict[str, str]] = [{"role": "system", "content": sys_text}]
        for turn in recent_turns[-8:]:
            role = "assistant" if turn.get("is_ai") else "user"
            content = str(turn.get("text") or "").strip()
            if not content:
                continue
            if role == "user":
                sp = str(turn.get("speaker_name") or "Participant")
                sr = str(turn.get("speaker_role") or "")
                content = f"{sp} ({sr}): {content}" if sr else f"{sp}: {content}"
            msgs.append({"role": role, "content": content})
        if not msgs or msgs[-1]["role"] != "user" or text not in msgs[-1]["content"]:
            label = f"{speaker_name} ({speaker_role})" if speaker_role else speaker_name
            msgs.append({"role": "user", "content": f"{label}: {text}"})

        mm_res = query_model_manager_llm(msgs, max_tokens=72, temperature=0.6)
        if mm_res.get("ok") and mm_res.get("reply"):
            return {
                "ok": True,
                "reply": _clean_spoken_reply(str(mm_res["reply"]), identity_name),
                "source": f"model_manager:{mm_res.get('model', 'local')}",
                "llm_ms": round((time.perf_counter() - t0) * 1000),
            }

        return {
            "ok": False,
            "error": (
                "No local Voice Brain available (OpenVINO iGPU/NPU worker not installed and no running LLM "
                "found in Roshi Model Manager). External MCP / Agent Board threads can still reply via `speak_in_room`."
            ),
        }
