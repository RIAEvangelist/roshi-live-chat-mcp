"""System Volume Control, Camera Presence Detection, Local Face Recognition, and Voice Command Parsing.

Zero mandatory third-party binaries on Windows:
  - **Master System Volume Control**: Pure-stdlib Windows Core Audio COM (`IAudioEndpointVolume`)
    to read/set/nudge master speaker volume (0–100%) and mute state when the user is across the room
    or right at the desk.
  - **Camera Presence & Distance Estimation**: Queries sibling `roshi-visual-sentiment-mcp`
    (`https://roshi.visual-sentiment.local/api/v1/live/latest`) first for zero webcam contention
    (face count, gaze_on_screen, bounding-box distance estimate `close` / `desk` / `across_room`,
    affect/focus state), and supports local face-profile matching against user-enrolled portraits
    stored strictly outside source repos under `<TWiN/Roshi-MCP>/shared/face_profiles/`.
  - **Hands-Free Across-The-Room Voice Command Parser**: Detects `"repeat"`, `"louder"`, `"quieter"`,
    and `"stop"` instantly before waking an LLM.
"""

from __future__ import annotations

import ctypes
import datetime as dt
import json
import math
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from .config import ensure_private_dir, get_shared_dir
from .roshi_ecosystem import _http_json

VISUAL_SENTIMENT_URL = "https://roshi.visual-sentiment.local"
FACE_RECOGNITION_URL = "https://roshi.face-id.local"
VOICE_RECOGNITION_URLS = (
    "https://roshi.voice-id.local",
    "https://roshi.voices.local",
    "https://roshi.voice-recognition.local",
)


def identify_speaker_via_voice_recognition(wav_path: Path, *, timeout: float = 1.2) -> dict[str, Any] | None:
    """Optionally identify an unknown speaker via sibling Voice Recognition MCP (if installed & online)."""
    import os

    env_url = os.environ.get("ROSHI_VOICE_ID_URL", "").strip().rstrip("/")
    candidates = ([env_url] if env_url else []) + list(VOICE_RECOGNITION_URLS)
    payload = {"audio_path": str(Path(wav_path).resolve())}
    for base in candidates:
        res = _http_json("POST", f"{base}/api/v1/identify", payload, timeout=timeout)
        if isinstance(res, dict) and res.get("matched") and res.get("display_name"):
            return {
                "display_name": str(res["display_name"]),
                "role": str(res.get("role") or "participant"),
                "confidence": float(res.get("confidence") or res.get("similarity") or 0.0),
                "source": base,
            }
    return None

if sys.platform == "win32":
    from ctypes import wintypes

    _HRESULT = ctypes.c_long
    _DWORD = wintypes.DWORD
    _POINTER = ctypes.POINTER
    _VOID = ctypes.c_void_p

    class _GUID(ctypes.Structure):
        _fields_ = [
            ("data1", _DWORD),
            ("data2", wintypes.WORD),
            ("data3", wintypes.WORD),
            ("data4", ctypes.c_ubyte * 8),
        ]

        @classmethod
        def parse(cls, value: str) -> "_GUID":
            return cls.from_buffer_copy(uuid.UUID(value).bytes_le)

    def _vt(ptr: Any, slot: int, restype: Any, *argtypes: Any) -> Any:
        table = ctypes.cast(ptr, _POINTER(_POINTER(_VOID))).contents
        return ctypes.WINFUNCTYPE(restype, _VOID, *argtypes)(table[slot])

    def _rel(ptr: Any) -> None:
        if ptr:
            try:
                _vt(ptr, 2, wintypes.ULONG)(ptr)
            except Exception:
                pass


def _with_endpoint_volume(fn: Any) -> dict[str, Any]:
    """Acquire Windows default render `IAudioEndpointVolume` COM pointer and invoke `fn(epv)`."""
    if sys.platform != "win32":
        return {"ok": False, "supported": False, "error": "System volume COM control is Windows-only."}
    ole = ctypes.WinDLL("ole32", use_last_error=True)
    ole.CoInitializeEx.argtypes = [_VOID, _DWORD]
    ole.CoInitializeEx.restype = _HRESULT
    ole.CoUninitialize.argtypes = []
    ole.CoUninitialize.restype = None
    ole.CoCreateInstance.argtypes = [_POINTER(_GUID), _VOID, _DWORD, _POINTER(_GUID), _POINTER(_VOID)]
    ole.CoCreateInstance.restype = _HRESULT

    hr_init = ole.CoInitializeEx(None, 0)
    should_uninit = hr_init in (0, 1)
    enumerator = _VOID()
    device = _VOID()
    epv = _VOID()
    try:
        clsid_enum = _GUID.parse("bcde0395-e52f-467c-8e3d-c4579291692e")
        iid_enum = _GUID.parse("a95664d2-9614-4f35-a746-de8db63617e6")
        if ole.CoCreateInstance(ctypes.byref(clsid_enum), None, 1, ctypes.byref(iid_enum), ctypes.byref(enumerator)) < 0:
            raise OSError("CoCreateInstance(MMDeviceEnumerator) failed")
        # GetDefaultAudioEndpoint(eRender=0, eConsole=0) -> slot 4
        if _vt(enumerator, 4, _HRESULT, ctypes.c_int, ctypes.c_int, _POINTER(_VOID))(enumerator, 0, 0, ctypes.byref(device)) < 0:
            raise OSError("GetDefaultAudioEndpoint failed")
        iid_epv = _GUID.parse("5cdf2c82-841e-4546-9722-0cf74078229a")
        # IMMDevice.Activate -> slot 3
        if _vt(device, 3, _HRESULT, _POINTER(_GUID), _DWORD, _VOID, _POINTER(_VOID))(
            device, ctypes.byref(iid_epv), 23, None, ctypes.byref(epv)
        ) < 0:
            raise OSError("IMMDevice.Activate(IAudioEndpointVolume) failed")
        return fn(epv)
    except Exception as exc:
        return {"ok": False, "supported": True, "error": str(exc)}
    finally:
        _rel(epv)
        _rel(device)
        _rel(enumerator)
        if should_uninit:
            try:
                ole.CoUninitialize()
            except Exception:
                pass


def get_system_volume() -> dict[str, Any]:
    """Read current Windows master speaker volume (0..100%) and mute status."""
    def _read(epv: Any) -> dict[str, Any]:
        scalar = ctypes.c_float()
        muted = wintypes.BOOL()
        # IAudioEndpointVolume slots: GetMasterVolumeLevelScalar=9, GetMute=15
        if _vt(epv, 9, _HRESULT, _POINTER(ctypes.c_float))(epv, ctypes.byref(scalar)) < 0:
            raise OSError("GetMasterVolumeLevelScalar failed")
        if _vt(epv, 15, _HRESULT, _POINTER(wintypes.BOOL))(epv, ctypes.byref(muted)) < 0:
            raise OSError("GetMute failed")
        return {
            "ok": True,
            "supported": True,
            "volume_pct": int(round(max(0.0, min(1.0, float(scalar.value))) * 100)),
            "muted": bool(muted.value),
        }

    return _with_endpoint_volume(_read)


def set_system_volume(
    *,
    volume_pct: int | None = None,
    delta_pct: int | None = None,
    mute: bool | None = None,
) -> dict[str, Any]:
    """Set or nudge Windows master speaker volume (0..100%) and optional mute state."""
    def _write(epv: Any) -> dict[str, Any]:
        cur = ctypes.c_float()
        _vt(epv, 9, _HRESULT, _POINTER(ctypes.c_float))(epv, ctypes.byref(cur))
        cur_pct = int(round(max(0.0, min(1.0, float(cur.value))) * 100))

        target_pct = cur_pct
        if volume_pct is not None:
            target_pct = max(0, min(100, int(volume_pct)))
        elif delta_pct is not None:
            target_pct = max(0, min(100, cur_pct + int(delta_pct)))

        if volume_pct is not None or delta_pct is not None:
            # SetMasterVolumeLevelScalar = slot 7
            hr = _vt(epv, 7, _HRESULT, ctypes.c_float, _VOID)(epv, ctypes.c_float(target_pct / 100.0), None)
            if hr < 0:
                raise OSError(f"SetMasterVolumeLevelScalar failed: 0x{hr & 0xFFFFFFFF:08X}")
        if mute is not None:
            # SetMute = slot 14
            hr = _vt(epv, 14, _HRESULT, wintypes.BOOL, _VOID)(epv, int(bool(mute)), None)
            if hr < 0:
                raise OSError(f"SetMute failed: 0x{hr & 0xFFFFFFFF:08X}")

        new_scalar = ctypes.c_float()
        new_muted = wintypes.BOOL()
        _vt(epv, 9, _HRESULT, _POINTER(ctypes.c_float))(epv, ctypes.byref(new_scalar))
        _vt(epv, 15, _HRESULT, _POINTER(wintypes.BOOL))(epv, ctypes.byref(new_muted))
        return {
            "ok": True,
            "supported": True,
            "previous_volume_pct": cur_pct,
            "volume_pct": int(round(max(0.0, min(1.0, float(new_scalar.value))) * 100)),
            "muted": bool(new_muted.value),
        }

    return _with_endpoint_volume(_write)


# ── Hands-Free Across-The-Room Voice Command Parser ─────────────────────────

_REPEAT_RE = re.compile(
    r"\b(repeat( that| please)?|say that again|what did you say|come again|pardon( me)?|"
    r"can you repeat|didn't hear( you| that)?|couldn't hear( you| that)?|say it again)\b",
    re.I,
)
_LOUDER_RE = re.compile(
    r"\b(louder|speak up|turn (it |the volume )?up|volume up|increase (the )?volume|too quiet|can't hear you)\b",
    re.I,
)
_QUIETER_RE = re.compile(
    r"\b(quieter|softer|turn (it |the volume )?down|volume down|lower (the )?volume|too loud)\b",
    re.I,
)
_STOP_RE = re.compile(r"^\s*(stop|stop talking|be quiet|never mind|hush|cancel)\s*[.!?]*\s*$", re.I)


def detect_room_voice_command(text: str) -> dict[str, Any] | None:
    """Detect zero-latency hands-free room commands (repeat, louder, quieter, stop)."""
    clean = str(text or "").strip()
    if not clean or len(clean) > 95:
        return None
    if _STOP_RE.match(clean):
        return {"command": "stop_speaking"}
    if _REPEAT_RE.search(clean):
        boost = bool(re.search(r"didn't hear|couldn't hear|louder|can't hear", clean, re.I))
        return {"command": "repeat", "boost_volume": boost}
    if _LOUDER_RE.search(clean):
        return {"command": "volume_up", "delta_pct": 15}
    if _QUIETER_RE.search(clean):
        return {"command": "volume_down", "delta_pct": -15}
    return None


# ── Camera Presence & Local Face Profile Matching ───────────────────────────

def get_face_profiles_dir() -> Path:
    return ensure_private_dir(get_shared_dir() / "face_profiles")


def _image_face_signature(image_path: Path) -> list[float]:
    """Compute a lightweight illumination-normalized 64-dim grayscale face descriptor (pure Pillow)."""
    from PIL import Image, ImageOps

    with Image.open(image_path) as im:
        gray = ImageOps.autocontrast(ImageOps.fit(im.convert("L"), (8, 8), method=Image.Resampling.LANCZOS))
        vals = [float(p) for p in gray.getdata()]
    mean = sum(vals) / max(1, len(vals))
    centered = [v - mean for v in vals]
    norm = math.sqrt(sum(v * v for v in centered)) or 1.0
    return [round(v / norm, 5) for v in centered]


def enroll_face_profile(
    *,
    person_id: str,
    display_name: str,
    image_path: str | Path,
    role: str = "participant",
) -> dict[str, Any]:
    """Enroll a known person's reference portrait into `<TWiN/Roshi-MCP>/shared/face_profiles/`."""
    src = Path(image_path).expanduser().resolve()
    if not src.is_file():
        return {"ok": False, "error": f"Image not found: {src}"}
    slug = re.sub(r"[^a-z0-9_-]+", "-", str(person_id or display_name).strip().lower()).strip("-") or "person"
    pdir = ensure_private_dir(get_face_profiles_dir() / slug)
    sig = _image_face_signature(src)
    meta = {
        "person_id": slug,
        "display_name": display_name.strip() or slug.title(),
        "role": role or "participant",
        "source_image": str(src),
        "signature": sig,
        "enrolled_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (pdir / "profile.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "profile": {k: v for k, v in meta.items() if k != "signature"}}


def list_face_profiles() -> list[dict[str, Any]]:
    root = get_face_profiles_dir()
    out: list[dict[str, Any]] = []
    for prof_file in sorted(root.glob("*/profile.json")):
        try:
            raw = json.loads(prof_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                out.append({k: v for k, v in raw.items() if k != "signature"})
        except Exception:
            pass
    return out


def match_face_image(snapshot_path: Path, threshold: float = 0.72) -> dict[str, Any]:
    """Match a face snapshot against local enrolled face profiles (cosine similarity)."""
    if not snapshot_path.is_file():
        return {"matched": False}
    try:
        probe = _image_face_signature(snapshot_path)
    except Exception:
        return {"matched": False}
    best_score = -1.0
    best_prof: dict[str, Any] | None = None
    for prof_file in get_face_profiles_dir().glob("*/profile.json"):
        try:
            raw = json.loads(prof_file.read_text(encoding="utf-8"))
            sig = raw.get("signature") or []
            if len(sig) == len(probe):
                score = sum(a * b for a, b in zip(probe, sig))
                if score > best_score:
                    best_score = score
                    best_prof = raw
        except Exception:
            continue
    if best_prof and best_score >= threshold:
        return {
            "matched": True,
            "person_id": best_prof.get("person_id", ""),
            "display_name": best_prof.get("display_name", ""),
            "role": best_prof.get("role", "participant"),
            "similarity": round(best_score, 3),
        }
    return {"matched": False, "best_similarity": round(max(0.0, best_score), 3)}


def check_camera_presence(*, wake_visual_sentiment: bool = True, max_age_sec: float = 20.0) -> dict[str, Any]:
    """Check whether someone is physically in front of the laptop camera, who they are, distance, gaze & emotion.

    Composable ecosystem lookup order:
      1. Shared `roshi-face-recognition-mcp` (`https://roshi.faces.local/`) if installed & online
         (returns known recognized identities from one central dataset across all Roshi MCPs!).
      2. Sibling `roshi-visual-sentiment-mcp` (`https://roshi.visual-sentiment.local/`) for zero-contention
         webcam face count, distance estimation (`close`/`desk`/`across_room`), gaze, and affect.
    """
    recognized_people: list[dict[str, Any]] = []
    face_svc = _http_json("GET", f"{FACE_RECOGNITION_URL}/api/v1/presence", timeout=0.9)
    if isinstance(face_svc, dict) and face_svc.get("ok"):
        recognized_people = list(face_svc.get("recognized_people") or face_svc.get("people") or [])
        if face_svc.get("present") is not None:
            return {
                "ok": True,
                "source": "roshi-face-recognition-mcp",
                "present": bool(face_svc.get("present")),
                "face_count": int(face_svc.get("face_count") or len(recognized_people)),
                "recognized_people": recognized_people,
                "distance_estimate": str(face_svc.get("distance_estimate") or "desk"),
                "suggested_volume_pct": int(face_svc.get("suggested_volume_pct") or 70),
                "gaze_on_screen": bool(face_svc.get("gaze_on_screen", True)),
            }

    health = _http_json("GET", f"{VISUAL_SENTIMENT_URL}/api/v1/health", timeout=1.2)
    if not isinstance(health, dict) or health.get("status") != "ok":
        return {
            "ok": False,
            "present": None,
            "source": "visual_sentiment_offline",
            "enrolled_face_profiles": len(list_face_profiles()),
            "hint": "Start roshi-visual-sentiment-mcp (https://roshi.visual-sentiment.local/) for live camera presence & gaze detection.",
        }

    mon = health.get("monitor") or {}
    if wake_visual_sentiment and not mon.get("running"):
        _http_json("POST", f"{VISUAL_SENTIMENT_URL}/api/v1/live/start", {}, timeout=2.0)

    latest = _http_json("GET", f"{VISUAL_SENTIMENT_URL}/api/v1/live/latest", timeout=1.5)
    primary = (latest or {}).get("primary") or mon.get("latest_primary") or {}
    ts_raw = str(primary.get("timestamp_utc") or "")
    age_sec: float | None = None
    if ts_raw:
        try:
            ts_dt = dt.datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
            age_sec = round(max(0.0, (dt.datetime.now(dt.timezone.utc) - ts_dt).total_seconds()), 1)
        except Exception:
            age_sec = None

    face_count = int(mon.get("latest_face_count") or (1 if primary else 0))
    signals = primary.get("modality_signals") or {}
    affect = primary.get("affect") or {}
    bbox = signals.get("face_bbox_norm") or {}
    bbox_w = float(bbox.get("w") or 0.0)

    is_fresh = age_sec is not None and age_sec <= max_age_sec
    present = bool(face_count > 0 and (is_fresh or mon.get("running")))
    if not present:
        distance = "away"
        suggested_volume_pct = 85
    elif bbox_w >= 0.28:
        distance = "close"
        suggested_volume_pct = 55
    elif bbox_w >= 0.16:
        distance = "desk"
        suggested_volume_pct = 70
    else:
        distance = "across_room"
        suggested_volume_pct = 90

    return {
        "ok": True,
        "source": "roshi-visual-sentiment-mcp",
        "present": present,
        "face_count": face_count if present else 0,
        "subject_label": str(primary.get("subject_label") or primary.get("subject_id") or ""),
        "gaze_on_screen": bool(signals.get("gaze_on_screen", False)) if present else False,
        "distance_estimate": distance,
        "suggested_volume_pct": suggested_volume_pct,
        "dominant_emotion": str(affect.get("dominant_emotion") or ""),
        "derived_states": affect.get("derived_states") or {},
        "sample_age_sec": age_sec,
        "camera_running": bool(mon.get("running")),
        "enrolled_face_profiles": len(list_face_profiles()),
    }
