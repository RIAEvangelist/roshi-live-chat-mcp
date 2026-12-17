"""3-Tier Multi-Accelerator Real-Time Lip-Sync & Talking-Head Engine for Roshi's Live Chat MCP.

Reuses the shared local lip-sync/OpenVINO venv (`~/.cache/roshi-google-meet-mcp/lipsync/venv`)
so zero multi-GB weights are duplicated across Google Meet MCP and Live Chat MCP:
  - **Tier 1 (`tier1_no_gpu`)**: 0 MB VRAM, 0% GPU/NPU, <15 ms latency, 20-30 fps Canvas2D
    anatomical jaw-slice lip-sync, eye saccades, curved eyelid blink, ear-perk, and speaking aura.
  - **Tier 2 (`tier2_igpu_npu`)**: Intel iGPU (`GPU.0`) / Intel AI Boost `NPU` via OpenVINO / DirectML
    running LivePortrait ONNX or Wav2Lip-ONNX with 0% discrete RTX GPU load.
  - **Tier 3 (`tier3_discrete_gpu`)**: Dedicated RTX GPU neural talking-head (MuseTalk / FasterLivePortrait)
    with automatic VRAM + utilization cascade down to Tier 2 / Tier 1 when RTX is busy on Nemotron/LLMs.
"""

from __future__ import annotations

import array
import base64
import datetime as dt
import json
import math
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

from .config import ensure_private_dir, get_default_avatars_dir, get_lipsync_cache_dir
from .roshi_ecosystem import get_model_manager_vram_status

DEFAULT_FPS = 20
DEFAULT_WIDTH = 480
DEFAULT_HEIGHT = 360
MIN_VRAM_FREE_MB_FOR_TIER3 = int(os.environ.get("ROSHI_LIVE_CHAT_MIN_VRAM_MB") or 2400)
MAX_DGPU_UTIL_FOR_TIER3 = int(os.environ.get("ROSHI_LIVE_CHAT_MAX_DGPU_UTIL") or 80)


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _lipsync_venv_python(cache_dir: Path | None = None) -> Path:
    root = Path(cache_dir or get_lipsync_cache_dir()) / "venv"
    return (root / "Scripts" / "python.exe") if sys.platform == "win32" else (root / "bin" / "python")


def probe_gpu() -> dict[str, Any]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {"available": False, "gpus": [], "best_free_vram_mb": 0, "best_total_vram_mb": 0, "best_utilization_pct": 0, "discrete_gpu_busy": False}
    try:
        proc = subprocess.run(
            [exe, "--query-gpu=name,memory.total,memory.free,memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=3.0,
            check=False,
        )
        if proc.returncode != 0:
            return {"available": False, "gpus": [], "best_free_vram_mb": 0, "best_total_vram_mb": 0, "best_utilization_pct": 0, "discrete_gpu_busy": False}
        gpus = []
        for line in proc.stdout.splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 5:
                util = int(float(parts[4])) if parts[4].replace(".", "", 1).isdigit() else 0
                gpus.append(
                    {
                        "name": parts[0],
                        "total_mb": int(float(parts[1])),
                        "free_mb": int(float(parts[2])),
                        "used_mb": int(float(parts[3])),
                        "utilization_pct": util,
                    }
                )
        best_free = max((g["free_mb"] for g in gpus), default=0)
        best_total = max((g["total_mb"] for g in gpus), default=0)
        best_util = min((g["utilization_pct"] for g in gpus), default=0)
        busy = bool(gpus and (best_util >= MAX_DGPU_UTIL_FOR_TIER3 or best_free < MIN_VRAM_FREE_MB_FOR_TIER3))
        return {
            "available": bool(gpus),
            "gpus": gpus,
            "best_free_vram_mb": best_free,
            "best_total_vram_mb": best_total,
            "best_utilization_pct": best_util,
            "discrete_gpu_busy": busy,
        }
    except Exception:
        return {"available": False, "gpus": [], "best_free_vram_mb": 0, "best_total_vram_mb": 0, "best_utilization_pct": 0, "discrete_gpu_busy": False}


def probe_igpu_npu(cache_dir: Path | None = None) -> dict[str, Any]:
    venv_py = _lipsync_venv_python(cache_dir)
    out: dict[str, Any] = {
        "igpu_available": False,
        "igpu_device": "",
        "igpu_name": "",
        "npu_available": False,
        "npu_name": "",
        "openvino_available": False,
        "directml_available": False,
        "openvino_devices": [],
        "ort_providers": [],
    }
    if not venv_py.is_file():
        return out
    try:
        code = (
            "import json; res={'ov':[],'ov_names':{},'ort':[]}\n"
            "try:\n"
            "  import openvino as ov\n"
            "  c=ov.Core(); res['ov']=list(c.available_devices)\n"
            "  for d in res['ov']:\n"
            "    try: res['ov_names'][d]=str(c.get_property(d,'FULL_DEVICE_NAME'))\n"
            "    except Exception: pass\n"
            "except Exception: pass\n"
            "try:\n"
            "  import onnxruntime as ort; res['ort']=list(ort.get_available_providers())\n"
            "except Exception: pass\n"
            "print(json.dumps(res))\n"
        )
        proc = subprocess.run([str(venv_py), "-c", code], capture_output=True, text=True, timeout=6.0, check=False)
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout.strip().splitlines()[-1])
            ov_devs = list(data.get("ov") or [])
            ov_names = dict(data.get("ov_names") or {})
            ort_provs = list(data.get("ort") or [])
            out["openvino_devices"] = ov_devs
            out["ort_providers"] = ort_provs
            out["openvino_available"] = bool(ov_devs)
            out["directml_available"] = "DmlExecutionProvider" in ort_provs
            for d in ov_devs:
                if d.startswith("GPU"):
                    out["igpu_available"] = True
                    out["igpu_device"] = d
                    out["igpu_name"] = ov_names.get(d, d)
                    break
            if "NPU" in ov_devs:
                out["npu_available"] = True
                out["npu_name"] = ov_names.get("NPU", "Intel AI Boost NPU")
    except Exception:
        pass
    return out


def get_lipsync_status(cache_dir: Path | None = None) -> dict[str, Any]:
    cache = Path(cache_dir or get_lipsync_cache_dir())
    venv_py = _lipsync_venv_python(cache)
    gpu = probe_gpu()
    igpu = probe_igpu_npu(cache)
    mm = get_model_manager_vram_status()
    lp_ready = any(
        (cache / "models" / sub).is_dir() and any((cache / "models" / sub).glob("*.onnx"))
        for sub in ("liveportrait-onnx", "liveportrait_onnx")
    )
    recommended = "tier1_no_gpu"
    if gpu["available"] and not gpu["discrete_gpu_busy"] and lp_ready:
        recommended = "tier3_discrete_gpu"
    elif lp_ready and (igpu["igpu_available"] or igpu["npu_available"]):
        recommended = "tier2_igpu_npu"
    return {
        "cache_dir": str(cache),
        "venv_ready": venv_py.is_file(),
        "liveportrait_onnx_ready": lp_ready,
        "recommended_tier": recommended,
        "tiers": {
            "tier1_no_gpu": {"ready": True, "vram_mb": 0, "fps": 24, "latency_ms": 15},
            "tier2_igpu_npu": {
                "ready": bool(lp_ready and (igpu["igpu_available"] or igpu["npu_available"])),
                "igpu_name": igpu["igpu_name"],
                "npu_name": igpu["npu_name"],
                "vram_mb": 0,
            },
            "tier3_discrete_gpu": {
                "ready": bool(gpu["available"] and not gpu["discrete_gpu_busy"]),
                "best_free_vram_mb": gpu["best_free_vram_mb"],
                "best_utilization_pct": gpu["best_utilization_pct"],
                "busy": gpu["discrete_gpu_busy"],
            },
        },
        "gpu": gpu,
        "igpu_npu": igpu,
        "model_manager_online": bool(mm.get("online")),
    }


def prepare_avatar_assets(
    identity_id: str,
    source_image_path: str | Path,
    *,
    avatars_dir: Path | None = None,
) -> dict[str, Any]:
    """Normalize an AI portrait into 480x360 and 384x384 PNGs for Canvas2D & neural lip-sync."""
    src = Path(source_image_path).expanduser().resolve()
    if not src.is_file():
        return {"ok": False, "error": f"Avatar image not found: {src}"}
    out_dir = ensure_private_dir(Path(avatars_dir or get_default_avatars_dir()) / identity_id)
    p480 = out_dir / "portrait_480x360.png"
    p384 = out_dir / "portrait_384x384.png"
    try:
        from PIL import Image, ImageOps

        with Image.open(src) as img:
            rgb = img.convert("RGB")
            fitted_480 = ImageOps.fit(rgb, (DEFAULT_WIDTH, DEFAULT_HEIGHT), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
            fitted_480.save(p480, "PNG")
            fitted_384 = ImageOps.fit(rgb, (384, 384), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
            fitted_384.save(p384, "PNG")
    except Exception as exc:
        return {"ok": False, "error": f"Avatar normalization failed: {exc}"}

    meta = {
        "identity_id": identity_id,
        "source": str(src),
        "portrait_480x360": str(p480),
        "portrait_384x384": str(p384),
        "anchors": {
            "mouth_x": 0.50,
            "mouth_y": 0.67,
            "mouth_w": 0.17,
            "eye_y": 0.44,
            "left_eye_x": 0.40,
            "right_eye_x": 0.60,
        },
        "prepared_at": _now_iso(),
    }
    (out_dir / "avatar_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, **meta}


def extract_viseme_timeline(audio_path: str | Path, *, fps: int = DEFAULT_FPS) -> dict[str, Any]:
    """Compute a lightweight, `<10ms` mouth-openness & lip-width viseme timeline from a WAV file."""
    p = Path(audio_path)
    if not p.is_file():
        return {"fps": fps, "duration_sec": 0.0, "frames": []}
    try:
        with wave.open(str(p), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            nframes = wf.getnframes()
            raw = wf.readframes(nframes)
        if sw != 2 or not raw:
            return {"fps": fps, "duration_sec": 0.0, "frames": []}
        samples = array.array("h")
        samples.frombytes(raw)
        if sys.byteorder != "little":
            samples.byteswap()
        if ch > 1:
            mono = array.array("h", (samples[i] for i in range(0, len(samples), ch)))
        else:
            mono = samples
        total_sec = len(mono) / float(max(1, sr))
        hop = max(1, int(sr / max(10, fps)))
        frames: list[dict[str, float]] = []
        peak = 1.0
        raw_rms: list[float] = []
        raw_zcr: list[float] = []
        for pos in range(0, len(mono), hop):
            seg = mono[pos : pos + hop]
            if not seg:
                break
            rms = math.sqrt(sum(s * s for s in seg) / len(seg)) / 32768.0
            crossings = 0
            prev = seg[0]
            for s in seg[1:]:
                if (prev < 0 <= s) or (prev >= 0 > s):
                    crossings += 1
                prev = s
            zcr = crossings / float(max(1, len(seg)))
            raw_rms.append(rms)
            raw_zcr.append(zcr)
            if rms > peak:
                peak = rms
        norm = max(0.06, peak)
        prev_open = 0.0
        for idx, (rms, zcr) in enumerate(zip(raw_rms, raw_zcr)):
            level = min(1.0, (rms / norm) ** 0.72)
            if rms < 0.008:
                level = 0.0
            smooth = prev_open * 0.30 + level * 0.70
            prev_open = smooth
            wide = min(1.0, max(0.0, (zcr - 0.04) * 5.0)) * (0.35 + 0.65 * smooth)
            if smooth < 0.06:
                vis = "SIL"
            elif smooth >= 0.56:
                vis = "AA"
            elif wide >= 0.45 and smooth >= 0.18:
                vis = "EE"
            elif smooth >= 0.24:
                vis = "OH"
            else:
                vis = "MM"
            frames.append(
                {
                    "t": round(idx / float(fps), 3),
                    "open": round(smooth, 3),
                    "wide": round(wide, 3),
                    "energy": round(smooth, 3),
                    "viseme": vis,
                }
            )
        return {"fps": fps, "duration_sec": round(total_sec, 3), "frames": frames}
    except Exception:
        return {"fps": fps, "duration_sec": 0.0, "frames": []}


def find_neural_rig_dir(identity_id: str) -> Path | None:
    """Locate a built 20-pose LivePortrait ONNX neural rig (`lp_rig/rig_manifest.json`) across Live Chat & Google Meet vaults."""
    from .config import get_google_meet_service_root

    for base in (get_default_avatars_dir(), get_google_meet_service_root() / "vault" / "avatars"):
        cand = base / identity_id / "lp_rig"
        if (cand / "rig_manifest.json").is_file() and (cand / "neutral.jpg").is_file():
            return cand
    return None


def get_neural_rig_manifest(identity_id: str) -> dict[str, Any] | None:
    rig_dir = find_neural_rig_dir(identity_id)
    if not rig_dir:
        return None
    try:
        manifest = json.loads((rig_dir / "rig_manifest.json").read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            return None
        manifest["rig_dir"] = str(rig_dir)
        manifest["ready"] = True
        return manifest
    except Exception:
        return None


def build_neural_rig_adaptive(
    identity_id: str,
    portrait_path: str | Path,
    *,
    preferred_tier: str = "auto",
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """Build a 20-pose 3D LivePortrait ONNX neural rig using RTX GPU when free, else Intel iGPU (0% RTX load)."""
    cache = Path(cache_dir or get_lipsync_cache_dir())
    venv_py = _lipsync_venv_python(cache)
    worker = Path(__file__).resolve().parent / "lipsync_worker.py"
    if not venv_py.is_file() or not worker.is_file():
        return {"ok": False, "error": "LivePortrait ONNX venv or worker not installed."}
    model_dir = None
    for sub in ("liveportrait-onnx", "liveportrait_onnx"):
        cand = cache / "models" / sub
        if cand.is_dir() and any(cand.glob("*.onnx")):
            model_dir = cand
            break
    if not model_dir:
        return {"ok": False, "error": "LivePortrait ONNX weights not found."}

    gpu = probe_gpu()
    if preferred_tier in ("tier2_igpu_npu", "tier3_discrete_gpu"):
        tier = preferred_tier
    elif gpu["available"] and not gpu["discrete_gpu_busy"]:
        tier = "tier3_discrete_gpu"
    else:
        tier = "tier2_igpu_npu"

    out_dir = ensure_private_dir(get_default_avatars_dir() / identity_id / "lp_rig")
    cmd = [
        str(venv_py),
        str(worker),
        "build-rig",
        "--portrait",
        str(Path(portrait_path).expanduser().resolve()),
        "--out-dir",
        str(out_dir),
        "--model-dir",
        str(model_dir),
        "--tier",
        tier,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    if proc.returncode != 0:
        return {"ok": False, "tier": tier, "error": (proc.stderr or proc.stdout or "rig build failed")[-400:]}
    manifest = get_neural_rig_manifest(identity_id)
    return {"ok": bool(manifest), "tier": tier, "manifest": manifest}


def read_avatar_data_uri(avatar_path: str | Path) -> str:
    p = Path(avatar_path)
    if not p.is_file():
        return ""
    ext = p.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "image/png")
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"
