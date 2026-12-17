"""Multi-AI Identity & Shared Human Speaker Roster Registry for Roshi's Live Chat MCP.

Zero PII is hardcoded in source code.
  - AI identities live in `<TWiN/Roshi-MCP>/live-chat/state/identities.json`
  - Automatically syncs/links existing canonical AI portraits & voice profiles from sibling
    `roshi-google-meet-mcp` (`<TWiN/Roshi-MCP>/google-meet/state/identities.json`) so existing
    AI personas (with prepared avatars & locked voices) work immediately on first launch!
  - Reads/writes optional human speaker rosters in `<TWiN/Roshi-MCP>/shared/speaker_rosters.json`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import threading
from pathlib import Path
from typing import Any

from . import TTS_ENGINES, VIDEO_MODES
from .config import (
    ensure_private_dir,
    get_default_avatars_dir,
    get_default_config_dir,
    get_google_meet_service_root,
    get_shared_dir,
    tighten_file_permissions,
)

_LOCK = threading.Lock()
_SLUG_RE = re.compile(r"[^a-z0-9_-]+")
_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def normalize_identity_id(raw: str) -> str:
    slug = _SLUG_RE.sub("-", str(raw or "").strip().lower()).strip("-_")
    if not slug:
        raise ValueError("identity_id must contain at least one letter or digit.")
    return slug[:64]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def identities_path(config_dir: Path | None = None) -> Path:
    return ensure_private_dir(Path(config_dir or get_default_config_dir())) / "identities.json"


def _default_store() -> dict[str, Any]:
    return {"version": 1, "default_identity_id": "", "identities": {}, "updated_at": ""}


def _atomic_write(path: Path, data: dict[str, Any]) -> None:
    ensure_private_dir(path.parent)
    tmp = path.with_suffix(f".json.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tighten_file_permissions(tmp)
    os.replace(tmp, path)
    tighten_file_permissions(path)


def _load_store(config_dir: Path | None = None) -> dict[str, Any]:
    path = identities_path(config_dir)
    if not path.is_file():
        return _default_store()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            store = _default_store()
            store.update(raw)
            if not isinstance(store.get("identities"), dict):
                store["identities"] = {}
            return store
    except Exception:
        pass
    return _default_store()


def _save_store(store: dict[str, Any], config_dir: Path | None = None) -> dict[str, Any]:
    store["updated_at"] = _now_iso()
    _atomic_write(identities_path(config_dir), store)
    return store


def _resolve_prepared_portrait(identity_id: str, avatar_image_path: str) -> str:
    """Return prepared 480x360 portrait if present in Live Chat or sibling Google Meet avatar vault."""
    for base in (get_default_avatars_dir(), get_google_meet_service_root() / "vault" / "avatars"):
        for fname in ("portrait_480x360.png", "portrait_384x384.png", "portrait.png"):
            cand = base / identity_id / fname
            if cand.is_file():
                return str(cand)
    raw = str(avatar_image_path or "").strip()
    if raw and Path(raw).expanduser().is_file():
        return str(Path(raw).expanduser().resolve())
    return ""


def _enrich_identity(rec: dict[str, Any], default_id: str) -> dict[str, Any]:
    out = dict(rec)
    iid = str(out.get("identity_id") or "")
    out["is_default"] = bool(default_id and iid == default_id)
    avatar_raw = str(out.get("avatar_image_path") or "").strip()
    resolved = _resolve_prepared_portrait(iid, avatar_raw)
    out["resolved_avatar_path"] = resolved
    out["avatar_exists"] = bool(resolved and Path(resolved).is_file())
    if out["avatar_exists"] and not out.get("avatar_sha256"):
        try:
            out["avatar_sha256"] = _sha256_file(Path(resolved))
        except OSError:
            out["avatar_sha256"] = ""
    return out


def sync_identities_from_google_meet(config_dir: Path | None = None) -> dict[str, Any]:
    """Import/merge canonical AI identities from sibling `roshi-google-meet-mcp` (non-destructive)."""
    meet_file = get_google_meet_service_root() / "state" / "identities.json"
    if not meet_file.is_file():
        return {"synced": 0, "source": str(meet_file), "found": False}
    try:
        meet_raw = json.loads(meet_file.read_text(encoding="utf-8"))
    except Exception:
        return {"synced": 0, "source": str(meet_file), "found": False}
    meet_ids = meet_raw.get("identities") if isinstance(meet_raw, dict) else None
    if not isinstance(meet_ids, dict):
        return {"synced": 0, "source": str(meet_file), "found": True}

    synced = 0
    with _LOCK:
        store = _load_store(config_dir)
        for raw_key, rec in meet_ids.items():
            if not isinstance(rec, dict):
                continue
            iid = normalize_identity_id(str(rec.get("identity_id") or raw_key))
            if iid in store["identities"]:
                continue
            store["identities"][iid] = {
                "identity_id": iid,
                "display_name": str(rec.get("display_name") or iid.title()),
                "voice_profile": str(rec.get("voice_profile") or ""),
                "tts_engine": "auto",
                "kokoro_voice": str(rec.get("kokoro_voice") or "af_heart"),
                "magpie_voice": str(rec.get("magpie_voice") or "Aria"),
                "avatar_image_path": str(rec.get("avatar_image_path") or ""),
                "avatar_sha256": str(rec.get("avatar_sha256") or ""),
                "accent_color": str(rec.get("accent_color") or "#38bdf8"),
                "video_mode": str(rec.get("video_mode") or "auto"),
                "system_prompt": str(rec.get("system_prompt") or ""),
                "ai_disclosure_badge": str(rec.get("ai_disclosure_badge") or "AI Partner"),
                "agent_board_alias": str(rec.get("agent_board_alias") or ""),
                "imported_from": "roshi-google-meet-mcp",
                "created_at": _now_iso(),
                "updated_at": _now_iso(),
            }
            if not store.get("default_identity_id"):
                store["default_identity_id"] = iid
            synced += 1
        if synced:
            _save_store(store, config_dir)
    return {"synced": synced, "source": str(meet_file), "found": True}


def list_identities(config_dir: Path | None = None, *, auto_sync_meet: bool = True) -> dict[str, Any]:
    with _LOCK:
        store = _load_store(config_dir)
    if auto_sync_meet and not store["identities"]:
        sync_identities_from_google_meet(config_dir)
        with _LOCK:
            store = _load_store(config_dir)
    default_id = str(store.get("default_identity_id") or "")
    items = [
        _enrich_identity(v, default_id)
        for v in sorted(store["identities"].values(), key=lambda x: str(x.get("identity_id") or ""))
    ]
    return {"count": len(items), "default_identity_id": default_id, "identities": items}


def get_identity(identity_id: str | None = None, config_dir: Path | None = None) -> dict[str, Any] | None:
    listing = list_identities(config_dir, auto_sync_meet=True)
    by_id = {str(x["identity_id"]): x for x in listing["identities"]}
    if not by_id:
        return None
    if identity_id:
        key = normalize_identity_id(identity_id)
        if key in by_id:
            return by_id[key]
        return None
    default_id = listing.get("default_identity_id") or ""
    if default_id and default_id in by_id:
        return by_id[default_id]
    return listing["identities"][0]


def upsert_identity(
    *,
    identity_id: str,
    display_name: str = "",
    voice_profile: str = "",
    tts_engine: str = "auto",
    kokoro_voice: str = "af_heart",
    magpie_voice: str = "Aria",
    avatar_image_path: str = "",
    accent_color: str = "#38bdf8",
    video_mode: str = "auto",
    system_prompt: str = "",
    ai_disclosure_badge: str = "AI Partner",
    agent_board_alias: str = "",
    set_default: bool = False,
    config_dir: Path | None = None,
) -> dict[str, Any]:
    iid = normalize_identity_id(identity_id)
    color = accent_color if _HEX_COLOR_RE.match(str(accent_color or "")) else "#38bdf8"
    vmode = video_mode if video_mode in VIDEO_MODES else "auto"
    teng = tts_engine if tts_engine in TTS_ENGINES else "auto"
    now = _now_iso()

    with _LOCK:
        store = _load_store(config_dir)
        prev = store["identities"].get(iid, {})
        rec = {
            "identity_id": iid,
            "display_name": (display_name or prev.get("display_name") or iid.title()).strip(),
            "voice_profile": voice_profile if voice_profile != "" else str(prev.get("voice_profile") or ""),
            "tts_engine": teng,
            "kokoro_voice": kokoro_voice or str(prev.get("kokoro_voice") or "af_heart"),
            "magpie_voice": magpie_voice or str(prev.get("magpie_voice") or "Aria"),
            "avatar_image_path": avatar_image_path if avatar_image_path != "" else str(prev.get("avatar_image_path") or ""),
            "avatar_sha256": str(prev.get("avatar_sha256") or ""),
            "accent_color": color,
            "video_mode": vmode,
            "system_prompt": system_prompt if system_prompt != "" else str(prev.get("system_prompt") or ""),
            "ai_disclosure_badge": ai_disclosure_badge or str(prev.get("ai_disclosure_badge") or "AI Partner"),
            "agent_board_alias": agent_board_alias if agent_board_alias != "" else str(prev.get("agent_board_alias") or ""),
            "created_at": str(prev.get("created_at") or now),
            "updated_at": now,
        }
        store["identities"][iid] = rec
        if set_default or not store.get("default_identity_id"):
            store["default_identity_id"] = iid
        _save_store(store, config_dir)
        default_id = str(store.get("default_identity_id") or "")
    return _enrich_identity(rec, default_id)


def remove_identity(identity_id: str, config_dir: Path | None = None) -> bool:
    iid = normalize_identity_id(identity_id)
    with _LOCK:
        store = _load_store(config_dir)
        if iid not in store["identities"]:
            return False
        del store["identities"][iid]
        if store.get("default_identity_id") == iid:
            store["default_identity_id"] = sorted(store["identities"].keys())[0] if store["identities"] else ""
        _save_store(store, config_dir)
    return True


def load_shared_speaker_roster() -> list[dict[str, str]]:
    """Read cross-MCP user-defined speaker names/roles from `<TWiN/Roshi-MCP>/shared/speaker_rosters.json`."""
    path = get_shared_dir() / "speaker_rosters.json"
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    out: list[dict[str, str]] = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, str) and item.strip():
                out.append({"name": item.strip(), "role": "participant"})
            elif isinstance(item, dict) and item.get("name"):
                out.append({"name": str(item["name"]).strip(), "role": str(item.get("role") or "participant").strip()})
    elif isinstance(raw, dict):
        for key, val in raw.items():
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, str) and item.strip():
                        out.append({"name": item.strip(), "role": key})
                    elif isinstance(item, dict) and item.get("name"):
                        out.append({"name": str(item["name"]).strip(), "role": str(item.get("role") or key).strip()})
    return out
