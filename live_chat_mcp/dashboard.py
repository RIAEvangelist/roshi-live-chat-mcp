"""HTTP Studio Dashboard, REST API, SSE Event Bus, and LAN Companion Server for Roshi's Live Chat MCP.

Serves:
  - `https://roshi.livechat.local/` (port 8814 behind `roshi-server-manager-mcp` TLS reverse proxy)
  - Full Studio UI (`/`) + Mobile/Laptop LAN Companion (`/join`)
  - Offline SVG QR + single-label mDNS + `#pair=<token>` cookie auth via `lan_share.py`
  - Real-time SSE room event stream (`/api/v1/rooms/<room_id>/events`)
  - PWA `/manifest.webmanifest` + `/sw.js` + `/assets/*`
"""

from __future__ import annotations

import json
import queue
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import CANONICAL_HOSTNAME, CANONICAL_URL, DEFAULT_DASHBOARD_PORT, SERVICE_ID, SERVICE_NAME, VERSION
from .audio_capture import list_audio_devices
from .config import get_default_audio_dir
from .dashboard_ui import LAN_JOIN_HTML, STUDIO_HTML
from .desktop_app import (
    SERVICE_WORKER_JS,
    build_web_manifest,
    get_app_install_status,
    mark_app_install_state,
    open_dashboard_window,
)
from .hosting import (
    build_hosting_status,
    configure_hosting_mode,
    get_effective_bearer_token,
    is_loopback_request,
    load_hosting_config,
)
from .identities import get_identity, list_identities, sync_identities_from_google_meet, upsert_identity
from .lan_share import bind_http_server_with_fallback, wrap_handler_with_lan_share
from .lipsync_engine import build_neural_rig_adaptive, find_neural_rig_dir, get_neural_rig_manifest, prepare_avatar_assets
from .presence_and_volume import check_camera_presence
from .room_manager import LiveRoomManager
from .roshi_ecosystem import register_with_server_manager

_REPO_ROOT = Path(__file__).resolve().parent.parent
_ASSETS_DIR = _REPO_ROOT / "assets"

_GLOBAL_LOCK = threading.RLock()
_GLOBAL_SERVER: ThreadingHTTPServer | None = None
_GLOBAL_THREAD: threading.Thread | None = None
_GLOBAL_MANAGER: LiveRoomManager | None = None
_GLOBAL_PORT: int = DEFAULT_DASHBOARD_PORT


def get_room_manager() -> LiveRoomManager:
    global _GLOBAL_MANAGER
    with _GLOBAL_LOCK:
        if _GLOBAL_MANAGER is None:
            _GLOBAL_MANAGER = LiveRoomManager()
            _GLOBAL_MANAGER.ensure_default_room()
        return _GLOBAL_MANAGER


def _make_handler(manager: LiveRoomManager, port_ref: list[int]) -> type[BaseHTTPRequestHandler]:
    class LiveChatHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: Any) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_bytes(self, code: int, content_type: str, data: bytes, cache: str = "no-store") -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", cache)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8")) if raw else {}

        def _is_loopback(self) -> bool:
            return is_loopback_request(self.client_address[0] if self.client_address else None, self.headers)

        def _require_loopback(self) -> bool:
            if not self._is_loopback():
                self._send_json(403, {"error": "This action is restricted to the local host."})
                return False
            return True

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/" or path == "/index.html":
                self._send_bytes(200, "text/html; charset=utf-8", STUDIO_HTML.encode("utf-8"))
                return
            if path == "/join":
                self._send_bytes(200, "text/html; charset=utf-8", LAN_JOIN_HTML.encode("utf-8"))
                return
            if path == "/manifest.webmanifest":
                self._send_bytes(200, "application/manifest+json", json.dumps(build_web_manifest()).encode("utf-8"))
                return
            if path == "/sw.js":
                self._send_bytes(200, "application/javascript; charset=utf-8", SERVICE_WORKER_JS.encode("utf-8"))
                return

            if path.startswith("/assets/"):
                fname = Path(path[len("/assets/") :]).name
                target = _ASSETS_DIR / fname
                if target.is_file():
                    ctype = "image/png" if target.suffix.lower() == ".png" else "application/octet-stream"
                    self._send_bytes(200, ctype, target.read_bytes(), cache="public, max-age=3600")
                    return
                self._send_json(404, {"error": "Asset not found"})
                return

            if path == "/api/v1/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "service": SERVICE_ID,
                        "name": SERVICE_NAME,
                        "version": VERSION,
                        "canonical_url": f"{CANONICAL_URL}/",
                        "port": port_ref[0],
                    },
                )
                return

            if path == "/api/v1/doctor":
                self._send_json(200, manager.doctor())
                return

            if path == "/api/v1/devices":
                self._send_json(200, list_audio_devices())
                return

            if path == "/api/v1/volume":
                self._send_json(200, manager.control_volume())
                return

            if path == "/api/v1/presence":
                self._send_json(200, check_camera_presence(wake_visual_sentiment=False))
                return

            if path == "/api/v1/hosting":
                self._send_json(200, build_hosting_status(port=port_ref[0], running=True))
                return

            if path == "/api/v1/app/status":
                self._send_json(200, get_app_install_status())
                return

            if path == "/api/v1/identities":
                self._send_json(200, list_identities())
                return

            if path.startswith("/api/v1/identities/") and path.endswith("/rig"):
                iid = path[len("/api/v1/identities/") : -len("/rig")].strip("/")
                manifest = get_neural_rig_manifest(iid)
                if manifest:
                    self._send_json(200, manifest)
                    return
                self._send_json(404, {"error": "Neural rig not built yet"})
                return

            if path.startswith("/api/v1/identities/") and "/rig/" in path:
                tail = path[len("/api/v1/identities/") :]
                iid, _, fname = tail.partition("/rig/")
                rig_dir = find_neural_rig_dir(iid.strip("/"))
                if rig_dir:
                    fp = rig_dir / Path(fname).name
                    if fp.is_file():
                        ctype = "image/jpeg" if fp.suffix.lower() in (".jpg", ".jpeg") else "image/png"
                        self._send_bytes(200, ctype, fp.read_bytes(), cache="public, max-age=3600")
                        return
                self._send_json(404, {"error": "Rig frame not found"})
                return

            if path.startswith("/api/v1/identities/") and path.endswith("/avatar"):
                iid = path[len("/api/v1/identities/") : -len("/avatar")].strip("/")
                ident = get_identity(iid)
                if ident and ident.get("resolved_avatar_path"):
                    p = Path(str(ident["resolved_avatar_path"]))
                    if p.is_file():
                        ext = p.suffix.lower().lstrip(".")
                        ctype = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "image/png")
                        self._send_bytes(200, ctype, p.read_bytes(), cache="public, max-age=300")
                        return
                self._send_json(404, {"error": "Avatar not found"})
                return

            if path.startswith("/api/v1/audio/"):
                fname = Path(path[len("/api/v1/audio/") :]).name
                target = get_default_audio_dir() / fname
                if target.is_file():
                    self._send_bytes(200, "audio/wav", target.read_bytes())
                    return
                self._send_json(404, {"error": "Audio file not found"})
                return

            if path == "/api/v1/search":
                q = (qs.get("q") or [""])[0]
                rid = (qs.get("room_id") or [""])[0]
                self._send_json(200, {"query": q, "results": manager.vault.search_utterances(q, room_id=rid)})
                return

            if path == "/api/v1/rooms":
                rooms = manager.vault.list_rooms()
                if not rooms:
                    manager.ensure_default_room()
                    rooms = manager.vault.list_rooms()
                self._send_json(200, {"rooms": rooms})
                return

            if path.startswith("/api/v1/rooms/"):
                parts = [p for p in path[len("/api/v1/rooms/") :].split("/") if p]
                if len(parts) == 1:
                    try:
                        self._send_json(200, manager.get_room_state(parts[0]))
                    except ValueError as exc:
                        self._send_json(404, {"error": str(exc)})
                    return
                if len(parts) == 2 and parts[1] == "events":
                    self._serve_sse(parts[0])
                    return

            self._send_json(404, {"error": f"Not found: {path}"})

        def _serve_sse(self, room_id: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            sub = manager.events.subscribe(room_id)
            try:
                self.wfile.write(b": connected\n\n")
                self.wfile.flush()
                while True:
                    try:
                        pkt = sub.get(timeout=15.0)
                        line = f"data: {json.dumps(pkt, ensure_ascii=False)}\n\n".encode("utf-8")
                        self.wfile.write(line)
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
            except Exception:
                pass
            finally:
                manager.events.unsubscribe(room_id, sub)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            try:
                if path == "/api/v1/hosting":
                    if not self._require_loopback():
                        return
                    body = self._read_json()
                    res = configure_hosting_mode(
                        str(body.get("mode") or "local_only"),
                        require_auth=bool(body.get("require_auth", True)),
                        rotate_token=bool(body.get("rotate_token", False)),
                        port=port_ref[0],
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/v1/volume":
                    if not self._require_loopback():
                        return
                    body = self._read_json()
                    self._send_json(
                        200,
                        manager.control_volume(
                            system_volume_pct=body.get("system_volume_pct"),
                            system_delta_pct=body.get("system_delta_pct"),
                            system_mute=body.get("system_mute"),
                            ai_volume_pct=body.get("ai_volume_pct"),
                        ),
                    )
                    return

                if path == "/api/v1/presence/check":
                    if not self._require_loopback():
                        return
                    body = self._read_json()
                    self._send_json(200, check_camera_presence(wake_visual_sentiment=bool(body.get("wake", True))))
                    return

                if path == "/api/v1/attention/toast":
                    if not self._require_loopback():
                        return
                    body = self._read_json()
                    rid = str(body.get("room_id") or manager.ensure_default_room()["room"]["room_id"])
                    res = manager.call_user_for_voice_chat(
                        room_id=rid,
                        prompt_text=str(body.get("prompt_text") or "Hey! Got a moment to chat?"),
                        title=str(body.get("title") or ""),
                        identity_id=str(body.get("identity_id") or ""),
                        check_presence_first=bool(body.get("check_presence_first", False)),
                        auto_adjust_volume=bool(body.get("auto_adjust_volume", False)),
                        show_toast=True,
                        speak_aloud=bool(body.get("speak_aloud", False)),
                        wait_for_answer_sec=0.0,
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/v1/app/install":
                    if not self._require_loopback():
                        return
                    self._send_json(200, mark_app_install_state(installed=True))
                    return

                if path == "/api/v1/app/dismiss-install":
                    if not self._require_loopback():
                        return
                    self._send_json(200, mark_app_install_state(dismissed=True))
                    return

                if path == "/api/v1/app/open":
                    if not self._require_loopback():
                        return
                    self._send_json(200, open_dashboard_window(port=port_ref[0]))
                    return

                if path == "/api/v1/identities/sync-meet":
                    if not self._require_loopback():
                        return
                    self._send_json(200, sync_identities_from_google_meet())
                    return

                if path == "/api/v1/identities":
                    if not self._require_loopback():
                        return
                    body = self._read_json()
                    ident = upsert_identity(
                        identity_id=str(body.get("identity_id") or ""),
                        display_name=str(body.get("display_name") or ""),
                        voice_profile=str(body.get("voice_profile") or ""),
                        tts_engine=str(body.get("tts_engine") or "auto"),
                        kokoro_voice=str(body.get("kokoro_voice") or "af_heart"),
                        magpie_voice=str(body.get("magpie_voice") or "Aria"),
                        avatar_image_path=str(body.get("avatar_image_path") or ""),
                        accent_color=str(body.get("accent_color") or "#38bdf8"),
                        video_mode=str(body.get("video_mode") or "auto"),
                        system_prompt=str(body.get("system_prompt") or ""),
                    )
                    if ident.get("avatar_image_path"):
                        prepare_avatar_assets(ident["identity_id"], ident["avatar_image_path"])
                    self._send_json(200, ident)
                    return

                if path == "/api/v1/rooms":
                    if not self._require_loopback():
                        return
                    body = self._read_json()
                    res = manager.create_room(
                        title=str(body.get("title") or "Live Sanctuary Room"),
                        description=str(body.get("description") or ""),
                        audio_mode=str(body.get("audio_mode") or "hybrid"),
                        ai_mode=str(body.get("ai_mode") or "live_conversational"),
                        voice_brain_mode=str(body.get("voice_brain_mode") or "both"),
                        radio_mode=bool(body.get("radio_mode", False)),
                        aec_enabled=bool(body.get("aec_enabled", True)),
                        barge_in_enabled=bool(body.get("barge_in_enabled", True)),
                    )
                    self._send_json(200, res)
                    return

                if path.startswith("/api/v1/rooms/"):
                    parts = [p for p in path[len("/api/v1/rooms/") :].split("/") if p]
                    rid = parts[0]
                    sub = "/".join(parts[1:])

                    if sub == "lan-join":
                        body = self._read_json()
                        part = manager.vault.upsert_participant(
                            room_id=rid,
                            display_name=str(body.get("display_name") or "LAN Guest"),
                            role=str(body.get("role") or "participant"),
                            is_ai=False,
                            source_type="lan_device",
                            accent_color="#34d399",
                        )
                        manager.events.publish(rid, "room_updated", {"participant_joined": part})
                        self._send_json(200, {"ok": True, "participant": part})
                        return

                    if sub == "lan-audio":
                        length = int(self.headers.get("Content-Length") or "0")
                        raw_wav = self.rfile.read(length) if length > 0 else b""
                        res = manager.ingest_lan_audio(
                            room_id=rid,
                            raw_wav=raw_wav,
                            participant_id=(qs.get("participant_id") or [""])[0],
                            display_name=(qs.get("display_name") or ["LAN Guest"])[0],
                            role=(qs.get("role") or ["participant"])[0],
                        )
                        self._send_json(200, res)
                        return

                    if sub == "message":
                        body = self._read_json()
                        res = manager.ingest_text_message(
                            room_id=rid,
                            text=str(body.get("text") or ""),
                            speaker_name=str(body.get("speaker_name") or "Host"),
                            speaker_role=str(body.get("speaker_role") or "host"),
                            participant_id=str(body.get("participant_id") or ""),
                        )
                        self._send_json(200, res)
                        return

                    # Host-only room controls below
                    if not self._require_loopback():
                        return

                    if sub == "capture/start":
                        res = manager.start_capture(rid)
                        self._send_json(200 if res.get("ok") else 400, res)
                        return

                    if sub == "capture/stop":
                        self._send_json(200, manager.stop_capture())
                        return

                    if sub == "participants":
                        body = self._read_json()
                        part = manager.vault.upsert_participant(
                            room_id=rid,
                            display_name=str(body.get("display_name") or "Participant"),
                            role=str(body.get("role") or "participant"),
                            is_ai=bool(body.get("is_ai", False)),
                            identity_id=str(body.get("identity_id") or ""),
                            source_type=str(body.get("source_type") or "shared_mic"),
                            mic_device_id=str(body.get("mic_device_id") or ""),
                            mic_device_name=str(body.get("mic_device_name") or ""),
                            diar_cluster=str(body.get("diar_cluster") or ""),
                        )
                        manager.events.publish(rid, "room_updated", {"participant": part})
                        self._send_json(200, {"ok": True, "participant": part})
                        return

                    if sub == "relabel":
                        body = self._read_json()
                        res = manager.vault.relabel_speaker(
                            room_id=rid,
                            new_name=str(body.get("new_name") or ""),
                            new_role=str(body.get("new_role") or ""),
                            diar_cluster=str(body.get("diar_cluster") or ""),
                            utterance_id=str(body.get("utterance_id") or ""),
                        )
                        manager.events.publish(rid, "room_updated", {"relabel": res})
                        self._send_json(200, res)
                        return

                    if sub == "speak":
                        body = self._read_json()
                        res = manager.speak_in_room(
                            room_id=rid,
                            text=str(body.get("text") or ""),
                            identity_id=str(body.get("identity_id") or ""),
                            tts_engine=str(body.get("tts_engine") or "auto"),
                            speech_id=str(body.get("speech_id") or ""),
                            interrupt_user=bool(body.get("interrupt_user", False)),
                            dry_run=bool(body.get("dry_run", False)),
                            confirm_speak=bool(body.get("confirm_speak", True)),
                        )
                        self._send_json(200 if res.get("ok") else 400, res)
                        return

                    if sub == "stop-speaking":
                        body = self._read_json()
                        res = manager.stop_speaking(room_id=rid, speech_id=str(body.get("speech_id") or ""))
                        self._send_json(200, res)
                        return

                    if sub == "repeat":
                        body = self._read_json()
                        res = manager.repeat_last_speech(
                            room_id=rid,
                            boost_volume=bool(body.get("boost_volume", False)),
                            volume_delta_pct=int(body.get("volume_delta_pct") or 15),
                        )
                        self._send_json(200 if res.get("ok") else 400, res)
                        return

                    if sub == "export":
                        self._send_json(200, manager.vault.export_room_bundle(rid))
                        return

                    if len(parts) == 4 and parts[1] == "queue" and parts[3] == "approve":
                        body = self._read_json()
                        res = manager.approve_queue_item(rid, parts[2], edited_text=body.get("text"))
                        self._send_json(200, res)
                        return

                    if len(parts) == 4 and parts[1] == "queue" and parts[3] == "dismiss":
                        item = manager.vault.update_speech_queue_item(parts[2], status="dismissed")
                        manager.events.publish(rid, "queue_update", {"item": item, "action": "dismissed"})
                        self._send_json(200, {"ok": True, "item": item})
                        return

                self._send_json(404, {"error": f"Not found: {path}"})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})

        def do_PATCH(self) -> None:
            if not self._require_loopback():
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/v1/rooms/"):
                rid = path[len("/api/v1/rooms/") :].strip("/")
                try:
                    body = self._read_json()
                    updated = manager.update_room_controls(rid, **body)
                    self._send_json(200, {"ok": True, "room": updated})
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
                return
            self._send_json(404, {"error": "Not found"})

        def do_DELETE(self) -> None:
            if not self._require_loopback():
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/v1/rooms/"):
                parts = [p for p in path[len("/api/v1/rooms/") :].split("/") if p]
                if len(parts) == 1:
                    ok = manager.vault.delete_room(parts[0])
                    self._send_json(200 if ok else 404, {"deleted": ok})
                    return
                if len(parts) == 3 and parts[1] == "participants":
                    ok = manager.vault.remove_participant(parts[0], parts[2])
                    manager.events.publish(parts[0], "room_updated", {"removed_participant": parts[2]})
                    self._send_json(200 if ok else 404, {"deleted": ok})
                    return
            self._send_json(404, {"error": "Not found"})

    def _get_lan_state(_handler: Any) -> dict[str, Any]:
        cfg = load_hosting_config()
        return {
            "intranet_enabled": cfg.get("mode") == "intranet",
            "require_auth": bool(cfg.get("require_auth", True)),
            "bearer_token": get_effective_bearer_token(),
            "port": port_ref[0],
        }

    return wrap_handler_with_lan_share(
        LiveChatHandler,
        service_name=SERVICE_NAME,
        local_hostname=CANONICAL_HOSTNAME,
        get_state_fn=_get_lan_state,
    )


def start_dashboard_server(
    *,
    port: int = DEFAULT_DASHBOARD_PORT,
    background: bool = True,
) -> dict[str, Any]:
    global _GLOBAL_SERVER, _GLOBAL_THREAD, _GLOBAL_PORT
    with _GLOBAL_LOCK:
        if _GLOBAL_SERVER is not None:
            return {
                "ok": True,
                "status": "already_running",
                "port": _GLOBAL_PORT,
                "canonical_url": f"{CANONICAL_URL}/",
            }
        mgr = get_room_manager()
        cfg = load_hosting_config()
        bind_host = "0.0.0.0" if cfg.get("mode") == "intranet" else "127.0.0.1"
        port_ref = [int(port)]
        handler_cls = _make_handler(mgr, port_ref)
        httpd, bound_port, _fell_back = bind_http_server_with_fallback(
            ThreadingHTTPServer,
            bind_host,
            int(port),
            handler_cls,
        )
        port_ref[0] = bound_port
        _GLOBAL_SERVER = httpd
        _GLOBAL_PORT = bound_port
        threading.Thread(
            target=register_with_server_manager,
            kwargs={
                "port": bound_port,
                "expected_exposure": str(cfg.get("mode") or "local_only"),
                "local_hostname": CANONICAL_HOSTNAME,
            },
            daemon=True,
        ).start()
        if background:
            t = threading.Thread(target=httpd.serve_forever, name="roshi-live-chat-http", daemon=True)
            t.start()
            _GLOBAL_THREAD = t
            return {
                "ok": True,
                "status": "started",
                "port": bound_port,
                "canonical_url": f"{CANONICAL_URL}/",
            }
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_dashboard_server()
    return {"ok": True, "status": "stopped", "port": bound_port}


def stop_dashboard_server() -> dict[str, Any]:
    global _GLOBAL_SERVER, _GLOBAL_THREAD
    with _GLOBAL_LOCK:
        srv = _GLOBAL_SERVER
        _GLOBAL_SERVER = None
        _GLOBAL_THREAD = None
        mgr = _GLOBAL_MANAGER
    if srv:
        try:
            srv.shutdown()
            srv.server_close()
        except Exception:
            pass
    if mgr:
        try:
            mgr.shutdown()
        except Exception:
            pass
    return {"ok": True, "status": "stopped"}
