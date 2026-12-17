"""FastMCP Server for Roshi's Live Chat MCP (`https://roshi.livechat.local/`).

Works seamlessly across Antigravity, Hermes, OpenClaw, goose, Cline, Continue, VS Code,
Codex, Claude Code, and standalone CLI/HTTP clients over stdio or Streamable HTTP.
"""

from __future__ import annotations

import json
import os
from typing import Any

from mcp.server.fastmcp import FastMCP

from . import CANONICAL_URL, DEFAULT_DASHBOARD_PORT, SERVICE_ID, SERVICE_NAME, VERSION
from .audio_capture import list_audio_devices
from .dashboard import get_room_manager, start_dashboard_server, stop_dashboard_server
from .desktop_app import open_dashboard_window
from .hosting import build_hosting_status, configure_hosting_mode
from .identities import (
    get_identity,
    list_identities,
    remove_identity,
    sync_identities_from_google_meet,
    upsert_identity,
)
from .lipsync_engine import build_neural_rig_adaptive, get_lipsync_status, prepare_avatar_assets
from .presence_and_volume import check_camera_presence
from .process_identity import apply_current_process_identity

mcp = FastMCP(
    name=SERVICE_ID,
    instructions=(
        "Roshi's Live Chat MCP — 100% local multi-person & multi-AI bidirectional live voice + video chat "
        "studio (https://roshi.livechat.local/). Uses persistent NVIDIA Nemotron-3-Diarization streaming, "
        "Windows Voice Capture DSP hardware AEC, controllable Shared-Mic / Multi-Mic / Hybrid / LAN QR rooms, "
        "3-tier AI talking-head video, and dual local Voice Brain + MCP/Agent Board thread control."
    ),
)


def _j(obj: Any) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False)


@mcp.tool()
def live_chat_doctor() -> str:
    """Inspect NVIDIA Nemotron streaming ASR + Diarization readiness, Windows Hardware AEC, local microphones, 3-tier AI video lip-sync, Voice Brain, and Roshi ecosystem status."""
    return _j(get_room_manager().doctor())


@mcp.tool()
def list_local_audio_devices() -> str:
    """List all connected local microphones (USB, Bluetooth, lavaliers, room arrays) and speakers with device IDs for multi-mic per-person room binding."""
    return _j(list_audio_devices())


@mcp.tool()
def create_room(
    title: str = "Live Sanctuary Room",
    description: str = "",
    audio_mode: str = "hybrid",
    ai_mode: str = "live_conversational",
    voice_brain_mode: str = "both",
    radio_mode: bool = False,
    aec_enabled: bool = True,
    barge_in_enabled: bool = True,
    silence_ms: int = 800,
    receipt_cue: str = "",
    ai_identities: list[str] | None = None,
    human_participants: list[dict[str, Any]] | None = None,
) -> str:
    """Create a live multi-person & multi-AI voice/video room.

    Args:
        title: Human-visible room name.
        audio_mode: `shared_mic_diarized` (1 mic + Nemotron-3-Diarization + AEC), `multi_mic_per_person` (dedicated physical mics per person), or `hybrid` (AEC diarized + dedicated mics + LAN devices).
        ai_mode: `listen_and_transcribe` (silent scribe), `whisper_approval` (stage replies for approval), `wake_word_or_direct` (reply when addressed), or `live_conversational` (full-duplex bidirectional).
        voice_brain_mode: `both` (instant local iGPU/NPU brain + MCP threads), `local_brain`, `mcp_agent_only`, or `off`.
        radio_mode: If true, uses 10s quiet fallback instead of normal 800ms turn pause.
        aec_enabled: Enable Windows Voice Capture DSP hardware echo cancellation on the central room mic.
        barge_in_enabled: Automatically stop active AI speech the instant a human starts talking.
        silence_ms: Normal pause endpointing duration in milliseconds (default 800).
        receipt_cue: Optional neutral spoken acknowledgement cue (e.g. 'Mm-hm.'); leave empty to disable.
        ai_identities: Optional list of AI identity IDs to add (defaults to default identity e.g. imported from Google Meet).
        human_participants: Optional list of participant dicts (`display_name`, `role`, `mic_device_id`, `diar_cluster`).
    """
    res = get_room_manager().create_room(
        title=title,
        description=description,
        audio_mode=audio_mode,
        ai_mode=ai_mode,
        voice_brain_mode=voice_brain_mode,
        radio_mode=radio_mode,
        aec_enabled=aec_enabled,
        barge_in_enabled=barge_in_enabled,
        silence_ms=silence_ms,
        receipt_cue=receipt_cue,
        ai_identities=ai_identities,
        human_participants=human_participants,
    )
    return _j(res)


@mcp.tool()
def list_rooms(limit: int = 30) -> str:
    """List saved and live rooms with participant and utterance counts."""
    mgr = get_room_manager()
    rooms = mgr.vault.list_rooms(limit=limit)
    return _j({"count": len(rooms), "rooms": rooms, "canonical_url": f"{CANONICAL_URL}/"})


@mcp.tool()
def get_room_state(room_id: str = "") -> str:
    """Inspect a live room's full state: audio/AI controls, active capture status, participants, mic bindings, recent transcript, and whisper queue."""
    mgr = get_room_manager()
    if not room_id:
        return _j(mgr.ensure_default_room())
    return _j(mgr.get_room_state(room_id))


@mcp.tool()
def update_room_controls(
    room_id: str,
    audio_mode: str | None = None,
    ai_mode: str | None = None,
    voice_brain_mode: str | None = None,
    radio_mode: bool | None = None,
    aec_enabled: bool | None = None,
    barge_in_enabled: bool | None = None,
    silence_ms: int | None = None,
    receipt_cue: str | None = None,
    title: str | None = None,
) -> str:
    """Dynamically switch room audio mode, AI participation mode, Voice Brain mode, AEC, barge-in, or Radio 10s timing mid-session."""
    updated = get_room_manager().update_room_controls(
        room_id,
        audio_mode=audio_mode,
        ai_mode=ai_mode,
        voice_brain_mode=voice_brain_mode,
        radio_mode=radio_mode,
        aec_enabled=aec_enabled,
        barge_in_enabled=barge_in_enabled,
        silence_ms=silence_ms,
        receipt_cue=receipt_cue,
        title=title,
    )
    return _j({"ok": True, "room": updated})


@mcp.tool()
def start_room_capture(room_id: str = "", warm_nemotron: bool = True) -> str:
    """Start live microphone capture (AEC shared mic, per-person dedicated mics, or hybrid) and warm the persistent NVIDIA Nemotron ASR + Diarization GPU worker."""
    mgr = get_room_manager()
    rid = room_id or mgr.ensure_default_room()["room"]["room_id"]
    return _j(mgr.start_capture(rid, warm_nemotron=warm_nemotron))


@mcp.tool()
def stop_room_capture() -> str:
    """Stop active live microphone capture cleanly while keeping the room transcript archived."""
    return _j(get_room_manager().stop_capture())


@mcp.tool()
def manage_participants(
    room_id: str,
    action: str = "list",
    participant_id: str = "",
    display_name: str = "",
    role: str = "participant",
    is_ai: bool = False,
    identity_id: str = "",
    mic_device_id: str = "",
    mic_device_name: str = "",
    diar_cluster: str = "",
    accent_color: str = "#38bdf8",
) -> str:
    """Manage human and AI participants in a room (`list`, `add`, `update`, `bind_mic`, `bind_diarization_cluster`, `remove`)."""
    mgr = get_room_manager()
    act = str(action or "list").strip().lower()
    if act == "list":
        return _j({"room_id": room_id, "participants": mgr.vault.list_participants(room_id)})
    if act == "remove":
        ok = mgr.vault.remove_participant(room_id, participant_id)
        mgr.events.publish(room_id, "room_updated", {"removed_participant": participant_id})
        return _j({"deleted": ok, "participant_id": participant_id})
    if act == "bind_diarization_cluster":
        part = mgr.vault.bind_diarization_cluster(room_id, diar_cluster, display_name, role=role)
        mgr.events.publish(room_id, "room_updated", {"participant": part})
        return _j({"ok": True, "participant": part})
    if act in ("add", "update", "bind_mic"):
        if is_ai and identity_id and not display_name:
            ident = get_identity(identity_id)
            if ident:
                display_name = str(ident["display_name"])
                accent_color = str(ident.get("accent_color") or accent_color)
        src = "ai" if is_ai else ("dedicated_mic" if mic_device_id else "shared_mic")
        part = mgr.vault.upsert_participant(
            room_id=room_id,
            participant_id=participant_id,
            display_name=display_name or "Participant",
            role="ai" if is_ai else role,
            is_ai=is_ai,
            identity_id=identity_id,
            source_type=src,
            mic_device_id=mic_device_id,
            mic_device_name=mic_device_name,
            diar_cluster=diar_cluster,
            accent_color=accent_color,
        )
        mgr.events.publish(room_id, "room_updated", {"participant": part})
        return _j({"ok": True, "participant": part})
    return _j({"error": f"Unknown action: {action}"})


@mcp.tool()
def manage_ai_identities(
    action: str = "list",
    identity_id: str = "",
    display_name: str = "",
    voice_profile: str = "",
    tts_engine: str = "auto",
    kokoro_voice: str = "af_heart",
    magpie_voice: str = "Aria",
    avatar_image_path: str = "",
    accent_color: str = "#38bdf8",
    video_mode: str = "auto",
    system_prompt: str = "",
    set_default: bool = False,
) -> str:
    """Manage AI identities (`list`, `sync_from_meet`, `upsert`, `prepare_avatar`, `remove`) with canonical portraits and locked voices."""
    act = str(action or "list").strip().lower()
    if act == "list":
        return _j(list_identities())
    if act == "sync_from_meet":
        return _j(sync_identities_from_google_meet())
    if act == "remove":
        return _j({"removed": remove_identity(identity_id), "identity_id": identity_id})
    if act == "prepare_avatar":
        ident = get_identity(identity_id)
        src = avatar_image_path or (str(ident.get("avatar_image_path") or "") if ident else "")
        return _j(prepare_avatar_assets(identity_id, src))
    if act == "upsert":
        rec = upsert_identity(
            identity_id=identity_id,
            display_name=display_name,
            voice_profile=voice_profile,
            tts_engine=tts_engine,
            kokoro_voice=kokoro_voice,
            magpie_voice=magpie_voice,
            avatar_image_path=avatar_image_path,
            accent_color=accent_color,
            video_mode=video_mode,
            system_prompt=system_prompt,
            set_default=set_default,
        )
        prep = prepare_avatar_assets(rec["identity_id"], rec["avatar_image_path"]) if rec.get("avatar_image_path") else None
        return _j({"ok": True, "identity": rec, "avatar_prep": prep})
    return _j({"error": f"Unknown action: {action}"})


@mcp.tool()
def speak_in_room(
    room_id: str,
    text: str,
    identity_id: str = "",
    tts_engine: str = "auto",
    speech_id: str = "",
    interrupt_user: bool = False,
    owner_agent: str = "",
    dry_run: bool = True,
    confirm_speak: bool = False,
) -> str:
    """Speak aloud as an AI identity into the live room with synchronized talking-head lip-sync video and exact `speech_id` barge-in control.

    Defaults to `dry_run=True` (stages in Whisper Approval queue). Pass `dry_run=False, confirm_speak=True` to speak immediately.
    """
    res = get_room_manager().speak_in_room(
        room_id=room_id,
        text=text,
        identity_id=identity_id,
        tts_engine=tts_engine,
        speech_id=speech_id,
        interrupt_user=interrupt_user,
        owner_agent=owner_agent,
        dry_run=dry_run,
        confirm_speak=confirm_speak,
    )
    return _j(res)


@mcp.tool()
def stop_speaking(room_id: str = "", speech_id: str = "") -> str:
    """Immediately stop active AI speech playback (optionally matching an exact `speech_id`) and reset the talking-head video canvas."""
    return _j(get_room_manager().stop_speaking(room_id=room_id, speech_id=speech_id))


@mcp.tool()
def manage_speech_queue(
    room_id: str,
    action: str = "list",
    item_id: str = "",
    edited_text: str | None = None,
) -> str:
    """Inspect or act on the room's whisper-approval / FIFO speech queue (`list`, `approve`, `dismiss`)."""
    mgr = get_room_manager()
    act = str(action or "list").strip().lower()
    if act == "list":
        return _j({"room_id": room_id, "items": mgr.vault.list_speech_queue(room_id, status="queued")})
    if act == "approve":
        return _j(mgr.approve_queue_item(room_id, item_id, edited_text=edited_text))
    if act == "dismiss":
        item = mgr.vault.update_speech_queue_item(item_id, status="dismissed")
        mgr.events.publish(room_id, "queue_update", {"item": item, "action": "dismissed"})
        return _j({"ok": True, "item": item})
    return _j({"error": f"Unknown action: {action}"})


@mcp.tool()
def read_room_transcript(
    room_id: str,
    since_seq: int = 0,
    limit: int = 100,
    speaker: str = "",
) -> str:
    """Read finalized diarized turns from a room (supports incremental `since_seq` cursor polling for attached MCP/Agent Board threads)."""
    utts = get_room_manager().vault.list_utterances(room_id, since_seq=since_seq, limit=limit, speaker=speaker)
    last_seq = utts[-1]["seq"] if utts else since_seq
    return _j({"room_id": room_id, "count": len(utts), "last_seq": last_seq, "utterances": utts})


@mcp.tool()
def relabel_speaker(
    room_id: str,
    new_name: str,
    diar_cluster: str = "",
    utterance_id: str = "",
    new_role: str = "",
) -> str:
    """Non-destructively rename a Nemotron diarization cluster (e.g. `D0` -> `Alex`) or single utterance across the live room while preserving audit history."""
    mgr = get_room_manager()
    res = mgr.vault.relabel_speaker(
        room_id=room_id,
        new_name=new_name,
        new_role=new_role,
        diar_cluster=diar_cluster,
        utterance_id=utterance_id,
    )
    mgr.events.publish(room_id, "room_updated", {"relabel": res})
    return _j(res)


@mcp.tool()
def search_rooms(query: str, room_id: str = "", limit: int = 30) -> str:
    """Full-text FTS5 search across all live and archived room transcripts."""
    hits = get_room_manager().vault.search_utterances(query, room_id=room_id, limit=limit)
    return _j({"query": query, "count": len(hits), "results": hits})


@mcp.tool()
def export_room_bundle(room_id: str) -> str:
    """Export a SHA-256 verified archive bundle (Markdown, JSON, SRT, and manifest.json) for a live chat room."""
    return _j(get_room_manager().vault.export_room_bundle(room_id))


@mcp.tool()
def repeat_last_speech(room_id: str = "", boost_volume: bool = False, volume_delta_pct: int = 15) -> str:
    """Instantly replay the AI's last spoken utterance in the room (optionally bumping system volume if the user couldn't hear from across the room)."""
    mgr = get_room_manager()
    rid = room_id or mgr.ensure_default_room()["room"]["room_id"]
    return _j(mgr.repeat_last_speech(room_id=rid, boost_volume=boost_volume, volume_delta_pct=volume_delta_pct))


@mcp.tool()
def control_volume(
    system_volume_pct: int | None = None,
    system_delta_pct: int | None = None,
    system_mute: bool | None = None,
    ai_volume_pct: int | None = None,
) -> str:
    """Read or adjust Windows master speaker volume (0-100%, relative delta, mute) and AI playback gain (20-200%) for across-the-room vs close-desk conversation."""
    return _j(
        get_room_manager().control_volume(
            system_volume_pct=system_volume_pct,
            system_delta_pct=system_delta_pct,
            system_mute=system_mute,
            ai_volume_pct=ai_volume_pct,
        )
    )


@mcp.tool()
def check_user_presence(wake_camera: bool = True) -> str:
    """Check whether someone is physically in front of the laptop camera, who they are (via shared roshi-face-recognition-mcp when installed), distance estimate (close/desk/across_room), suggested volume, and gaze/affect (via roshi-visual-sentiment-mcp)."""
    return _j(check_camera_presence(wake_visual_sentiment=wake_camera))


@mcp.tool()
def call_user_for_voice_chat(
    prompt_text: str,
    title: str = "",
    room_id: str = "",
    identity_id: str = "",
    check_presence_first: bool = True,
    auto_adjust_volume: bool = True,
    show_toast: bool = True,
    speak_aloud: bool = True,
    wait_for_answer_sec: float = 0.0,
) -> str:
    """Call the user on their laptop when an AI needs to talk: checks camera presence, adjusts volume for distance, pops a bottom-right desktop toast, speaks the question aloud, and optionally listens for their spoken answer so the agent can operate from it."""
    mgr = get_room_manager()
    rid = room_id or mgr.ensure_default_room()["room"]["room_id"]
    return _j(
        mgr.call_user_for_voice_chat(
            room_id=rid,
            prompt_text=prompt_text,
            title=title,
            identity_id=identity_id,
            check_presence_first=check_presence_first,
            auto_adjust_volume=auto_adjust_volume,
            show_toast=show_toast,
            speak_aloud=speak_aloud,
            wait_for_answer_sec=wait_for_answer_sec,
        )
    )


@mcp.tool()
def manage_lipsync_and_brain(action: str = "status", device: str = "GPU.0", identity_id: str = "") -> str:
    """Inspect, warm, or adaptively build the 3-tier LivePortrait 3D lip-sync rig (RTX GPU when free, else Intel iGPU) and OpenVINO Voice Brain (`status`, `warm_brain`, `stop_brain`, `build_rig`)."""
    mgr = get_room_manager()
    act = str(action or "status").strip().lower()
    if act == "build_rig":
        ident = get_identity(identity_id) if identity_id else get_identity()
        if not ident or not ident.get("resolved_avatar_path"):
            return _j({"ok": False, "error": "Identity or portrait image not found."})
        return _j(build_neural_rig_adaptive(str(ident["identity_id"]), str(ident["resolved_avatar_path"])))
    if act == "warm_brain":
        ident = get_identity(identity_id) if identity_id else get_identity()
        mgr.brain.requested_device = str(device or "GPU.0").strip().upper()
        res = mgr.brain.start_openvino_worker(
            identity_name=str(ident["display_name"]) if ident else "AI Assistant",
            system_prompt=str(ident.get("system_prompt") or "") if ident else "",
        )
        return _j(res)
    if act == "stop_brain":
        mgr.brain.stop()
        return _j({"ok": True, "status": "stopped"})
    return _j({"lipsync": get_lipsync_status(), "voice_brain": mgr.brain.status()})


@mcp.tool()
def manage_hosting(
    action: str = "status",
    require_auth: bool = True,
    port: int = DEFAULT_DASHBOARD_PORT,
) -> str:
    """Manage Live Chat Studio local-only vs Intranet (LAN) hosting (`status`, `enable_intranet`, `disable_intranet`, `start`, `stop`, `rotate_token`)."""
    act = str(action or "status").strip().lower()
    if act == "status":
        return _j(build_hosting_status(port=port))
    if act == "start":
        return _j(start_dashboard_server(port=port, background=True))
    if act == "stop":
        return _j(stop_dashboard_server())
    if act == "enable_intranet":
        res = configure_hosting_mode("intranet", require_auth=require_auth, port=port)
        return _j(res)
    if act == "disable_intranet":
        res = configure_hosting_mode("local_only", require_auth=require_auth, port=port)
        return _j(res)
    if act == "rotate_token":
        cfg = build_hosting_status(port=port)
        res = configure_hosting_mode(cfg["mode"], require_auth=require_auth, rotate_token=True, port=port)
        return _j(res)
    return _j({"error": f"Unknown hosting action: {action}"})


@mcp.tool()
def open_dashboard(port: int = DEFAULT_DASHBOARD_PORT) -> str:
    """Open Roshi's Live Chat Studio (`https://roshi.livechat.local/`) in its installed PWA or chromeless desktop app window."""
    start_dashboard_server(port=port, background=True)
    return _j(open_dashboard_window(port=port))


def main() -> None:
    apply_current_process_identity(SERVICE_ID, SERVICE_NAME)
    transport = os.environ.get("ROSHI_LIVE_CHAT_TRANSPORT", "stdio").strip().lower()
    if transport in ("streamable-http", "http"):
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
