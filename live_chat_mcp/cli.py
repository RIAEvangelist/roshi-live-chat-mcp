"""Standalone CLI for Roshi's Live Chat MCP (`roshi-live-chat-cli`).

Supports Hermes, OpenClaw, goose, shell scripts, and local human operators directly:
  - `roshi-live-chat-cli doctor`
  - `roshi-live-chat-cli devices`
  - `roshi-live-chat-cli rooms list|create|export`
  - `roshi-live-chat-cli hosting status|start|serve|stop|enable-intranet|disable-intranet|rotate-token|open-dashboard`
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import CANONICAL_URL, DEFAULT_DASHBOARD_PORT, SERVICE_ID, SERVICE_NAME, VERSION
from .audio_capture import list_audio_devices
from .dashboard import get_room_manager, start_dashboard_server, stop_dashboard_server
from .desktop_app import open_dashboard_window
from .hosting import build_hosting_status, configure_hosting_mode
from .process_identity import apply_current_process_identity


def _print_json(obj: Any) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    apply_current_process_identity(SERVICE_ID, SERVICE_NAME)
    parser = argparse.ArgumentParser(prog="roshi-live-chat-cli", description=f"{SERVICE_NAME} v{VERSION}")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("doctor", help="Check Nemotron ASR/Diarization, AEC, mics, lip-sync, and ecosystem")
    sub.add_parser("devices", help="List local microphones and speaker devices")

    p_rooms = sub.add_parser("rooms", help="Manage live chat rooms")
    sub_rooms = p_rooms.add_subparsers(dest="rooms_cmd")
    sub_rooms.add_parser("list")
    p_rcreate = sub_rooms.add_parser("create")
    p_rcreate.add_argument("--title", default="Live Sanctuary Room")
    p_rcreate.add_argument("--audio-mode", default="hybrid")
    p_rcreate.add_argument("--ai-mode", default="live_conversational")
    p_rexport = sub_rooms.add_parser("export")
    p_rexport.add_argument("room_id")

    p_host = sub.add_parser("hosting", help="Manage Studio daemon and Local-Only / Intranet (LAN) hosting")
    sub_host = p_host.add_subparsers(dest="host_cmd")
    for act in ("status", "start", "serve", "stop", "enable-intranet", "disable-intranet", "rotate-token", "open-dashboard"):
        p_a = sub_host.add_parser(act)
        p_a.add_argument("--port", type=int, default=DEFAULT_DASHBOARD_PORT)

    args = parser.parse_args(argv)
    if args.cmd == "doctor":
        _print_json(get_room_manager().doctor())
        return 0
    if args.cmd == "devices":
        _print_json(list_audio_devices())
        return 0
    if args.cmd == "rooms":
        mgr = get_room_manager()
        if args.rooms_cmd == "create":
            _print_json(mgr.create_room(title=args.title, audio_mode=args.audio_mode, ai_mode=args.ai_mode))
            return 0
        if args.rooms_cmd == "export":
            _print_json(mgr.vault.export_room_bundle(args.room_id))
            return 0
        _print_json({"rooms": mgr.vault.list_rooms()})
        return 0
    if args.cmd == "hosting":
        port = getattr(args, "port", DEFAULT_DASHBOARD_PORT)
        hc = args.host_cmd or "status"
        if hc == "status":
            _print_json(build_hosting_status(port=port))
        elif hc in ("start", "serve"):
            _print_json(start_dashboard_server(port=port, background=False))
        elif hc == "stop":
            _print_json(stop_dashboard_server())
        elif hc == "enable-intranet":
            _print_json(configure_hosting_mode("intranet", require_auth=True, port=port))
        elif hc == "disable-intranet":
            _print_json(configure_hosting_mode("local_only", require_auth=True, port=port))
        elif hc == "rotate-token":
            st = build_hosting_status(port=port)
            _print_json(configure_hosting_mode(st["mode"], require_auth=True, rotate_token=True, port=port))
        elif hc == "open-dashboard":
            _print_json(open_dashboard_window(port=port))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
