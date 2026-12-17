"""Live Multi-Person & Multi-AI Room Orchestrator for Roshi's Live Chat MCP.

Connects all subsystems into one clean, thread-safe live room controller:
  - Controllable Audio Modes:
      1. `shared_mic_diarized`: Central computer mic with Windows Hardware AEC + live NVIDIA Nemotron-3-Diarization
      2. `multi_mic_per_person`: Dedicated local microphones (USB/BT/headsets) bound 1-to-1 per human participant
      3. `hybrid`: Central AEC diarized mic + per-person local mics + LAN browser `/join` audio streams
  - Controllable AI Participation Modes:
      1. `listen_and_transcribe`: Silent real-time multi-person scribe (ideal for supervised/moderated rooms)
      2. `whisper_approval`: AI drafts replies into approval queue (click Approve & Speak)
      3. `wake_word_or_direct`: AI responds only when addressed by name or messaged directly
      4. `live_conversational`: Full-duplex bidirectional voice with hardware AEC & instant barge-in auto-mute
  - Real-Time SSE Event Bus: Pushes partials, finalized diarized turns, audio levels, ear-perk cues,
    and synchronized AI video lip-sync timelines to Studio (`https://roshi.livechat.local/`) and `/join` LAN devices.
"""

from __future__ import annotations

import datetime as dt
import json
import queue
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from .attention_toast import show_desktop_attention_toast
from .audio_capture import (
    InterruptibleAudioPlayer,
    WinMMMicCapture,
    WindowsEchoCapture,
    list_audio_devices,
    pcm16_rms_db,
    wav_bytes_to_pcm16_16k_mono,
    write_pcm16_wav,
)
from .config import ensure_private_dir, get_default_audio_dir
from .identities import get_identity, list_identities
from .lipsync_engine import extract_viseme_timeline, get_lipsync_status, get_neural_rig_manifest, probe_gpu
from .nemotron_engine import PersistentNemotronEngine
from .presence_and_volume import (
    check_camera_presence,
    detect_room_voice_command,
    get_system_volume,
    identify_speaker_via_voice_recognition,
    set_system_volume,
)
from .roshi_ecosystem import (
    ecosystem_status,
    publish_agent_board_event,
    synthesize_via_speech_daemon,
)
from .vault import LiveChatVault
from .voice_brain import LocalVoiceBrain, should_ai_respond


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


class _RoomEventBus:
    """Fan-out SSE event bus for Studio dashboards, LAN `/join` guests, and attached MCP agents."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[queue.Queue[dict[str, Any]]]] = {}

    def subscribe(self, room_id: str) -> queue.Queue[dict[str, Any]]:
        q: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=256)
        with self._lock:
            self._subscribers.setdefault(room_id, []).append(q)
        return q

    def unsubscribe(self, room_id: str, q: queue.Queue[dict[str, Any]]) -> None:
        with self._lock:
            lst = self._subscribers.get(room_id)
            if lst and q in lst:
                lst.remove(q)

    def publish(self, room_id: str, event_type: str, data: dict[str, Any]) -> None:
        pkt = {"event": event_type, "room_id": room_id, "ts": _now_iso(), "data": data}
        with self._lock:
            targets = list(self._subscribers.get(room_id, [])) + list(self._subscribers.get("*", []))
        for q in targets:
            try:
                q.put_nowait(pkt)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(pkt)
                except Exception:
                    pass


class LiveRoomManager:
    """Singleton daemon manager coordinating rooms, capture workers, Nemotron, Voice Brain, and playback."""

    def __init__(self, vault: LiveChatVault | None = None) -> None:
        self.vault = vault or LiveChatVault()
        self.nemotron = PersistentNemotronEngine()
        self.player = InterruptibleAudioPlayer()
        self.brain = LocalVoiceBrain()
        self.events = _RoomEventBus()
        self.audio_dir = ensure_private_dir(get_default_audio_dir())

        self._lock = threading.RLock()
        self._active_capture_room: str = ""
        self._capture_stop = threading.Event()
        self._capture_threads: list[threading.Thread] = []
        self._aec_capture: WindowsEchoCapture | None = None
        self._mic_captures: list[WinMMMicCapture] = []
        self._render_wave_id: int | None = None
        self._speech_lock = threading.Lock()
        self._speaking_state: dict[str, Any] = {"speaking": False, "room_id": "", "speech_id": "", "identity_id": ""}
        self._ai_volume_pct: int = 100
        self._last_spoken_by_room: dict[str, dict[str, Any]] = {}
        self._pending_questions: dict[str, dict[str, Any]] = {}

    # ── Diagnostics ─────────────────────────────────────────────────────────

    def doctor(self) -> dict[str, Any]:
        nemo = self.nemotron.status()
        audio = list_audio_devices()
        lipsync = get_lipsync_status()
        brain = self.brain.status()
        eco = ecosystem_status()
        identities = list_identities()
        missing: list[str] = []
        if not nemo.get("ready"):
            missing.append("NeMo-Speech.cpp C runtime or Nemotron ASR/Diarization GGUF models")
        if not eco["speech_daemon"]["online"]:
            missing.append("roshi-speech-mcp trigger daemon (https://roshi.speech.local/) for TTS output")
        return {
            "ready": bool(nemo.get("ready")),
            "missing_dependencies": missing,
            "nemotron": nemo,
            "audio_devices": audio,
            "aec_supported": bool(audio.get("aec_supported")),
            "lipsync": lipsync,
            "voice_brain": brain,
            "identities_count": identities.get("count", 0),
            "default_identity_id": identities.get("default_identity_id", ""),
            "ecosystem": eco,
            "active_capture_room": self._active_capture_room,
        }

    # ── Room Creation & Controls ────────────────────────────────────────────

    def create_room(
        self,
        *,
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
    ) -> dict[str, Any]:
        room = self.vault.create_room(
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
        )
        rid = room["room_id"]

        # Attach requested AI identities (or default AI identity if available)
        ai_ids = list(ai_identities or [])
        if not ai_ids:
            default_id = get_identity()
            if default_id:
                ai_ids = [str(default_id["identity_id"])]
        for iid in ai_ids:
            ident = get_identity(iid)
            if ident:
                self.vault.upsert_participant(
                    room_id=rid,
                    display_name=str(ident["display_name"]),
                    role="ai",
                    is_ai=True,
                    identity_id=str(ident["identity_id"]),
                    source_type="ai",
                    accent_color=str(ident.get("accent_color") or "#d4a853"),
                )

        for hp in human_participants or []:
            if not isinstance(hp, dict) or not hp.get("display_name"):
                continue
            self.vault.upsert_participant(
                room_id=rid,
                display_name=str(hp["display_name"]),
                role=str(hp.get("role") or "participant"),
                is_ai=False,
                source_type=str(hp.get("source_type") or ("dedicated_mic" if hp.get("mic_device_id") else "shared_mic")),
                mic_device_id=str(hp.get("mic_device_id") or ""),
                mic_device_name=str(hp.get("mic_device_name") or ""),
                diar_cluster=str(hp.get("diar_cluster") or ""),
                accent_color=str(hp.get("accent_color") or "#38bdf8"),
            )

        return self.get_room_state(rid)

    def ensure_default_room(self) -> dict[str, Any]:
        rooms = self.vault.list_rooms(limit=1)
        if rooms:
            return self.get_room_state(rooms[0]["room_id"])
        return self.create_room(
            title="Sanctuary Live Room",
            description="Multi-person & multi-AI live voice + talking-head video room",
            audio_mode="hybrid",
            ai_mode="live_conversational",
            voice_brain_mode="both",
        )

    def get_room_state(self, room_id: str) -> dict[str, Any]:
        room = self.vault.get_room(room_id)
        if not room:
            raise ValueError(f"Room not found: {room_id}")
        participants = self.vault.list_participants(room_id)
        utterances = self.vault.list_utterances(room_id, limit=120)
        queue_items = self.vault.list_speech_queue(room_id, status="queued")
        with self._lock:
            capturing = self._active_capture_room == room_id and not self._capture_stop.is_set()
            speaking = dict(self._speaking_state) if self._speaking_state.get("room_id") == room_id else {"speaking": False}
        # Enrich AI participants with portrait & 20-pose LivePortrait neural rig URLs
        for p in participants:
            if p.get("is_ai") and p.get("identity_id"):
                ident = get_identity(str(p["identity_id"]))
                if ident:
                    iid = str(ident["identity_id"])
                    rig = get_neural_rig_manifest(iid)
                    p["avatar_exists"] = bool(ident.get("avatar_exists"))
                    p["avatar_url"] = f"/api/v1/identities/{iid}/avatar"
                    p["rig_ready"] = bool(rig and rig.get("ready"))
                    p["rig_url"] = f"/api/v1/identities/{iid}/rig" if p["rig_ready"] else ""
                    p["rig_tier"] = str(rig.get("tier") or "") if rig else ""
                    p["rig_device"] = str(rig.get("device_name") or "") if rig else ""
                    p["voice_profile"] = ident.get("voice_profile", "")
                    p["video_mode"] = ident.get("video_mode", "auto")
        return {
            "room": room,
            "capturing": capturing,
            "speaking": speaking,
            "participants": participants,
            "utterances": utterances,
            "speech_queue": queue_items,
            "nemotron": self.nemotron.status(),
            "lipsync": get_lipsync_status(),
            "volume": {
                "ai_volume_pct": self._ai_volume_pct,
                "system": get_system_volume(),
            },
            "last_spoken": self._last_spoken_by_room.get(room_id),
        }

    def update_room_controls(self, room_id: str, **controls: Any) -> dict[str, Any]:
        updated = self.vault.update_room(room_id, **controls)
        if not updated:
            raise ValueError(f"Room not found: {room_id}")
        self.events.publish(room_id, "room_updated", {"room": updated})
        return updated

    # ── Live Capture (Shared AEC Mic + Multi-Mic Per Person + Hybrid) ──────

    def start_capture(self, room_id: str, *, warm_nemotron: bool = True) -> dict[str, Any]:
        room = self.vault.get_room(room_id)
        if not room:
            raise ValueError(f"Room not found: {room_id}")

        with self._lock:
            if self._active_capture_room and self._active_capture_room != room_id:
                self.stop_capture()
            elif self._active_capture_room == room_id and not self._capture_stop.is_set():
                return {"ok": True, "status": "already_capturing", "room_id": room_id}

        nemo_res: dict[str, Any] = {"ok": True}
        if warm_nemotron:
            nemo_res = self.nemotron.ensure_started()
            if not nemo_res.get("ok"):
                return nemo_res

        with self._lock:
            self._capture_stop = threading.Event()
            self._active_capture_room = room_id
            self._capture_threads = []
            self._mic_captures = []
            self._aec_capture = None
            self._render_wave_id = None

        audio_mode = str(room["audio_mode"])
        participants = self.vault.list_participants(room_id, active_only=True)
        started_channels: list[dict[str, Any]] = []
        warnings: list[str] = []

        # 1. Start Central Room Mic (with Hardware AEC on Windows when enabled)
        if audio_mode in ("shared_mic_diarized", "hybrid"):
            cap_obj: Any = None
            used_aec = False
            if sys.platform == "win32" and room.get("aec_enabled", True):
                try:
                    aec = WindowsEchoCapture()
                    aec.start()
                    self._aec_capture = aec
                    self._render_wave_id = aec.render_wave_id
                    cap_obj = aec
                    used_aec = True
                except Exception as exc:
                    warnings.append(f"Hardware AEC unavailable ({exc}); falling back to standard WinMM mic.")
            if cap_obj is None:
                mic = WinMMMicCapture(device_id=-1)
                mic.start()
                self._mic_captures.append(mic)
                cap_obj = mic
            t = threading.Thread(
                target=self._capture_loop,
                kwargs={
                    "room_id": room_id,
                    "capture": cap_obj,
                    "channel_label": "shared_aec_mic" if used_aec else "shared_mic",
                    "enable_diarization": True,
                    "bound_participant": None,
                },
                name=f"live-shared-{room_id}",
                daemon=True,
            )
            t.start()
            self._capture_threads.append(t)
            started_channels.append({"channel": "shared_aec_mic" if used_aec else "shared_mic", "aec": used_aec, "diarized": True})

        # 2. Start Dedicated Per-Person Microphones (deduplicating default mic already owned by AEC in hybrid mode!)
        if audio_mode in ("multi_mic_per_person", "hybrid"):
            mic_participants = [p for p in participants if not p["is_ai"] and str(p.get("mic_device_id") or "").strip() != ""]
            default_mic_owned_by_aec = bool(audio_mode == "hybrid" and started_channels)
            seen_dev_ids: set[str] = set()
            for p in mic_participants:
                dev_id = str(p["mic_device_id"]).strip()
                if dev_id in seen_dev_ids:
                    continue
                if default_mic_owned_by_aec and dev_id in ("0", "-1", "default"):
                    warnings.append(
                        f"Skipped duplicate capture on default mic ({dev_id}) for {p['display_name']} because Hybrid AEC already captures it."
                    )
                    continue
                seen_dev_ids.add(dev_id)
                try:
                    mic = WinMMMicCapture(device_id=dev_id)
                    mic.start()
                    self._mic_captures.append(mic)
                    t = threading.Thread(
                        target=self._capture_loop,
                        kwargs={
                            "room_id": room_id,
                            "capture": mic,
                            "channel_label": f"mic:{dev_id}",
                            "enable_diarization": False,
                            "bound_participant": p,
                        },
                        name=f"live-mic-{p['participant_id']}",
                        daemon=True,
                    )
                    t.start()
                    self._capture_threads.append(t)
                    started_channels.append(
                        {
                            "channel": f"mic:{dev_id}",
                            "participant": p["display_name"],
                            "role": p["role"],
                            "diarized": False,
                        }
                    )
                except Exception as exc:
                    warnings.append(f"Mic {dev_id} ({p['display_name']}) failed: {exc}")

            if audio_mode == "multi_mic_per_person" and not mic_participants:
                warnings.append("No participants have a physical mic_device_id bound yet; bind mics via manage_participants or switch to hybrid/shared_mic_diarized.")

        self.vault.update_room(room_id, status="live")
        self.events.publish(
            room_id,
            "capture_started",
            {"channels": started_channels, "warnings": warnings, "nemotron": self.nemotron.status()},
        )
        return {
            "ok": True,
            "status": "capturing",
            "room_id": room_id,
            "channels": started_channels,
            "warnings": warnings,
            "nemotron": self.nemotron.status(),
        }

    def stop_capture(self) -> dict[str, Any]:
        with self._lock:
            rid = self._active_capture_room
            self._capture_stop.set()
            aec = self._aec_capture
            mics = list(self._mic_captures)
            threads = list(self._capture_threads)
            self._aec_capture = None
            self._mic_captures = []
            self._capture_threads = []
            self._active_capture_room = ""
            self._render_wave_id = None
        if aec:
            try:
                aec.close()
            except Exception:
                pass
        for m in mics:
            try:
                m.close()
            except Exception:
                pass
        for t in threads:
            if t.is_alive():
                t.join(timeout=2.0)
        if rid:
            self.vault.update_room(rid, status="idle")
            self.events.publish(rid, "capture_stopped", {"room_id": rid})
        return {"ok": True, "stopped_room_id": rid}

    def _capture_loop(
        self,
        *,
        room_id: str,
        capture: Any,
        channel_label: str,
        enable_diarization: bool,
        bound_participant: dict[str, Any] | None,
    ) -> None:
        """Continuous VAD + barge-in + Nemotron streaming/diarization loop for one audio channel."""
        speech_threshold_db = -36.0
        barge_in_threshold_db = -30.0
        pre_roll: list[bytes] = []
        active_pcm: bytearray = bytearray()
        in_speech = False
        last_voice_mono = 0.0
        speech_started_iso = ""
        last_level_emit = 0.0
        last_partial_emit = 0.0
        barge_in_frames = 0

        while not self._capture_stop.is_set():
            try:
                frame = capture.read_frame(timeout=0.15)
            except Exception as exc:
                self.events.publish(room_id, "capture_error", {"channel": channel_label, "error": str(exc)})
                break
            if not frame:
                continue

            now_mono = time.monotonic()
            db = pcm16_rms_db(frame)

            # Throttle live RMS audio meter updates (~12 Hz)
            if now_mono - last_level_emit >= 0.085:
                last_level_emit = now_mono
                self.events.publish(
                    room_id,
                    "audio_level",
                    {
                        "channel": channel_label,
                        "participant": bound_participant["display_name"] if bound_participant else "Room Mic",
                        "db": db,
                        "speaking": db >= speech_threshold_db,
                    },
                )

            room = self.vault.get_room(room_id)
            if not room:
                break
            silence_sec = 10.0 if room.get("radio_mode") else max(0.35, float(room.get("silence_ms", 800)) / 1000.0)

            # Barge-in check: if human speaks decisively while AI is playing, stop AI immediately!
            if room.get("barge_in_enabled", True) and self.player.is_playing:
                if db >= barge_in_threshold_db:
                    barge_in_frames += 1
                    if barge_in_frames >= 3:
                        self.stop_speaking(room_id=room_id, reason="human_barge_in")
                        barge_in_frames = 0
                else:
                    barge_in_frames = 0

            if db >= speech_threshold_db:
                if not in_speech:
                    in_speech = True
                    speech_started_iso = _now_iso()
                    active_pcm = bytearray(b"".join(pre_roll[-4:]))
                    self.events.publish(
                        room_id,
                        "ear_perk",
                        {
                            "channel": channel_label,
                            "speaker": bound_participant["display_name"] if bound_participant else "Listening...",
                        },
                    )
                active_pcm.extend(frame)
                last_voice_mono = now_mono

                # Periodic live partial caption preview every ~1.2s during long utterances
                if len(active_pcm) >= 16000 * 2 and (now_mono - last_partial_emit) >= 1.2:
                    last_partial_emit = now_mono
                    partial = self.nemotron.transcribe_pcm(bytes(active_pcm), enable_diarization=enable_diarization)
                    if partial.get("ok") and partial.get("text"):
                        self.events.publish(
                            room_id,
                            "utterance_partial",
                            {
                                "channel": channel_label,
                                "speaker": bound_participant["display_name"] if bound_participant else "Room Mic",
                                "text": partial["text"],
                            },
                        )
            else:
                if in_speech:
                    active_pcm.extend(frame)
                    if (now_mono - last_voice_mono) >= silence_sec or len(active_pcm) >= 16000 * 2 * 45:
                        clip = bytes(active_pcm)
                        active_pcm = bytearray()
                        in_speech = False
                        if len(clip) >= 16000 * 2 * 0.25:
                            self._process_recorded_pcm(
                                room_id=room_id,
                                pcm16=clip,
                                channel_label=channel_label,
                                enable_diarization=enable_diarization,
                                bound_participant=bound_participant,
                                started_at=speech_started_iso,
                            )
                else:
                    pre_roll.append(frame)
                    if len(pre_roll) > 6:
                        pre_roll.pop(0)

    def ingest_lan_audio(
        self,
        *,
        room_id: str,
        raw_wav: bytes,
        participant_id: str = "",
        display_name: str = "LAN Guest",
        role: str = "participant",
        enable_diarization: bool = False,
    ) -> dict[str, Any]:
        """Accept WAV audio uploaded from a LAN phone/laptop `/join` page into the live room."""
        room = self.vault.get_room(room_id)
        if not room:
            raise ValueError(f"Room not found: {room_id}")
        pcm16 = wav_bytes_to_pcm16_16k_mono(raw_wav)
        part = {
            "participant_id": participant_id,
            "display_name": display_name,
            "role": role,
        }
        utterances = self._process_recorded_pcm(
            room_id=room_id,
            pcm16=pcm16,
            channel_label=f"lan:{display_name}",
            enable_diarization=enable_diarization,
            bound_participant=None if enable_diarization else part,
            started_at=_now_iso(),
        )
        return {"ok": True, "utterances": utterances}

    def ingest_text_message(
        self,
        *,
        room_id: str,
        text: str,
        speaker_name: str = "Host",
        speaker_role: str = "host",
        participant_id: str = "",
        trigger_ai: bool = True,
    ) -> dict[str, Any]:
        """Record a typed human message into the live room and optionally trigger AI voice/video response."""
        clean = str(text or "").strip()
        if not clean:
            raise ValueError("Message text is empty.")
        utt = self.vault.record_utterance(
            room_id=room_id,
            speaker_name=speaker_name,
            speaker_role=speaker_role,
            participant_id=participant_id,
            is_ai=False,
            source_channel="text_chat",
            text=clean,
        )
        self.events.publish(room_id, "utterance_final", {"utterance": utt})
        if trigger_ai:
            threading.Thread(
                target=self._handle_ai_turn_reaction,
                args=(room_id, utt, True),
                daemon=True,
            ).start()
        return {"ok": True, "utterance": utt}

    def _process_recorded_pcm(
        self,
        *,
        room_id: str,
        pcm16: bytes,
        channel_label: str,
        enable_diarization: bool,
        bound_participant: dict[str, Any] | None,
        started_at: str,
    ) -> list[dict[str, Any]]:
        dur_sec = round(len(pcm16) / (16000.0 * 2.0), 2)
        wav_path = self.audio_dir / f"{room_id}-{uuid.uuid4().hex[:8]}.wav"
        write_pcm16_wav(wav_path, pcm16, sample_rate=16000, channels=1)

        res = self.nemotron.transcribe_pcm(pcm16, sample_rate=16000, enable_diarization=enable_diarization)
        if not res.get("ok"):
            self.events.publish(room_id, "transcription_error", {"error": res.get("error", "Nemotron failed")})
            return []

        turns = res.get("turns") or []
        recorded: list[dict[str, Any]] = []
        for turn in turns:
            text = str(turn.get("text") or "").strip()
            if not text:
                continue
            raw_cluster = str(turn.get("diar_cluster") or "")
            if bound_participant is not None:
                pid = str(bound_participant.get("participant_id") or "")
                sp_name = str(bound_participant.get("display_name") or "Participant")
                sp_role = str(bound_participant.get("role") or "participant")
            else:
                pid, sp_name, sp_role = self.vault.resolve_speaker_for_cluster(room_id, raw_cluster)
                # If speaker is still a generic diarization label ("Speaker 1"), optionally ask Voice Recognition MCP
                if not pid and sp_name.startswith("Speaker ") and wav_path.is_file():
                    vr = identify_speaker_via_voice_recognition(wav_path)
                    if vr and vr.get("display_name"):
                        bound = self.vault.bind_diarization_cluster(
                            room_id,
                            raw_cluster,
                            str(vr["display_name"]),
                            role=str(vr.get("role") or "participant"),
                        )
                        pid = str(bound["participant_id"])
                        sp_name = str(bound["display_name"])
                        sp_role = str(bound["role"])

            utt = self.vault.record_utterance(
                room_id=room_id,
                speaker_name=sp_name,
                speaker_role=sp_role,
                participant_id=pid,
                is_ai=False,
                source_channel=channel_label,
                raw_diar_cluster=raw_cluster if enable_diarization else "",
                text=text,
                words=turn.get("words") or [],
                audio_path=str(wav_path),
                duration_sec=dur_sec,
                started_at=started_at,
                ended_at=_now_iso(),
            )
            recorded.append(utt)
            self.events.publish(room_id, "utterance_final", {"utterance": utt})

        if recorded:
            last_utt = recorded[-1]
            # 1. Check for instant hands-free across-the-room commands ("repeat", "louder", "quieter", "stop")
            vcmd = detect_room_voice_command(str(last_utt["text"]))
            if vcmd:
                threading.Thread(target=self._execute_voice_command, args=(room_id, vcmd), daemon=True).start()
                return recorded

            # 2. Resolve any pending voice question waiting on the user's spoken answer!
            self._resolve_pending_question(room_id, last_utt)

            # Notify Agent Board gently if an external agent wants push visibility
            publish_agent_board_event(
                channel="general",
                subject=f"[Live Chat {room_id}] {last_utt['speaker_name']}",
                body=f"{last_utt['speaker_name']} ({last_utt['speaker_role']}): {last_utt['text']}",
                metadata={"room_id": room_id, "utterance_id": last_utt["utterance_id"], "seq": last_utt["seq"]},
            )
            threading.Thread(
                target=self._handle_ai_turn_reaction,
                args=(room_id, last_utt, False),
                daemon=True,
            ).start()
        return recorded

    def _execute_voice_command(self, room_id: str, vcmd: dict[str, Any]) -> None:
        cmd = str(vcmd.get("command") or "")
        if cmd == "stop_speaking":
            self.stop_speaking(room_id=room_id, reason="voice_command_stop")
            return
        if cmd == "repeat":
            self.repeat_last_speech(room_id=room_id, boost_volume=bool(vcmd.get("boost_volume", False)))
            return
        if cmd in ("volume_up", "volume_down"):
            delta = int(vcmd.get("delta_pct") or (15 if cmd == "volume_up" else -15))
            res = self.control_volume(system_delta_pct=delta)
            vol = res.get("system", {}).get("volume_pct", "")
            msg = f"Volume adjusted to {vol} percent." if vol != "" else "Volume adjusted."
            self.speak_in_room(room_id=room_id, text=msg, tts_engine="kokoro", dry_run=False, confirm_speak=True, record_transcript=False)

    def _resolve_pending_question(self, room_id: str, utt: dict[str, Any]) -> None:
        with self._lock:
            pending = self._pending_questions.get(room_id)
            if pending and not pending["event"].is_set():
                pending["answer"] = {
                    "answered": True,
                    "answer_text": utt["text"],
                    "speaker_name": utt["speaker_name"],
                    "speaker_role": utt["speaker_role"],
                    "utterance_id": utt["utterance_id"],
                    "answered_at": _now_iso(),
                }
                pending["event"].set()

    def control_volume(
        self,
        *,
        system_volume_pct: int | None = None,
        system_delta_pct: int | None = None,
        system_mute: bool | None = None,
        ai_volume_pct: int | None = None,
    ) -> dict[str, Any]:
        if ai_volume_pct is not None:
            self._ai_volume_pct = max(20, min(200, int(ai_volume_pct)))
        if system_volume_pct is not None or system_delta_pct is not None or system_mute is not None:
            sys_res = set_system_volume(
                volume_pct=system_volume_pct,
                delta_pct=system_delta_pct,
                mute=system_mute,
            )
        else:
            sys_res = get_system_volume()
        return {"ok": True, "ai_volume_pct": self._ai_volume_pct, "system": sys_res}

    def repeat_last_speech(
        self,
        *,
        room_id: str,
        boost_volume: bool = False,
        volume_delta_pct: int = 15,
    ) -> dict[str, Any]:
        """Instantly replay the AI's last spoken utterance (optionally bumping system volume if user couldn't hear)."""
        last = self._last_spoken_by_room.get(room_id)
        if not last:
            utts = [u for u in self.vault.list_utterances(room_id, limit=50) if u.get("is_ai")]
            if not utts:
                return {"ok": False, "error": "No previous AI speech to repeat in this room."}
            u = utts[-1]
            last = {
                "text": u["text"],
                "wav_path": u.get("audio_path", ""),
                "identity_id": "",
                "speaker_name": u["speaker_name"],
                "engine": u.get("tts_engine", "kokoro"),
            }
        vol_res = None
        if boost_volume:
            vol_res = self.control_volume(system_delta_pct=volume_delta_pct)
        wav_p = Path(str(last.get("wav_path") or ""))
        if wav_p.is_file():
            sid = f"rep-{uuid.uuid4().hex[:8]}"
            visemes = extract_viseme_timeline(wav_p, fps=24)
            audio_url = f"/api/v1/audio/{wav_p.name}"
            iid = str(last.get("identity_id") or "kit")
            with self._speech_lock:
                with self._lock:
                    self._speaking_state = {
                        "speaking": True,
                        "room_id": room_id,
                        "speech_id": sid,
                        "identity_id": iid,
                        "speaker_name": str(last.get("speaker_name") or "AI"),
                        "text": str(last.get("text") or ""),
                        "audio_url": audio_url,
                        "visemes": visemes,
                        "engine": str(last.get("engine") or "repeat"),
                        "started_at": _now_iso(),
                    }
                self.events.publish(room_id, "ai_speaking", dict(self._speaking_state))
                play_res = self.player.play_wav(
                    wav_p,
                    speech_id=sid,
                    render_wave_id=self._render_wave_id,
                    gain=self._ai_volume_pct / 100.0,
                )
                with self._lock:
                    if self._speaking_state.get("speech_id") == sid:
                        self._speaking_state = {"speaking": False, "room_id": room_id, "speech_id": ""}
                self.events.publish(room_id, "ai_stopped", {"speech_id": sid, "identity_id": iid, "interrupted": bool(play_res.get("interrupted"))})
            return {"ok": True, "status": "repeated", "text": last["text"], "volume": vol_res, **play_res}
        return self.speak_in_room(
            room_id=room_id,
            text=str(last["text"]),
            identity_id=str(last.get("identity_id") or ""),
            dry_run=False,
            confirm_speak=True,
            record_transcript=False,
        )

    def call_user_for_voice_chat(
        self,
        *,
        room_id: str,
        prompt_text: str,
        title: str = "",
        identity_id: str = "",
        check_presence_first: bool = True,
        auto_adjust_volume: bool = True,
        show_toast: bool = True,
        speak_aloud: bool = True,
        wait_for_answer_sec: float = 0.0,
    ) -> dict[str, Any]:
        """Notify the user via desktop toast + spoken prompt (checking camera presence first) and optionally wait for their spoken answer."""
        presence: dict[str, Any] | None = None
        vol_info: dict[str, Any] | None = None
        if check_presence_first:
            presence = check_camera_presence(wake_visual_sentiment=True)
            if auto_adjust_volume and presence.get("ok") and presence.get("suggested_volume_pct"):
                vol_info = self.control_volume(system_volume_pct=int(presence["suggested_volume_pct"]))

        ident = get_identity(identity_id) if identity_id else get_identity()
        ai_name = str(ident["display_name"]) if ident else "AI Partner"
        avatar = str(ident.get("resolved_avatar_path") or "") if ident else ""

        toast_res = None
        if show_toast:
            toast_res = show_desktop_attention_toast(
                title=title or f"{ai_name} wants to talk",
                message=prompt_text,
                room_id=room_id,
                ai_name=ai_name,
                avatar_path=avatar,
            )

        speak_res = None
        if speak_aloud and prompt_text.strip():
            speak_res = self.speak_in_room(
                room_id=room_id,
                text=prompt_text,
                identity_id=identity_id,
                dry_run=False,
                confirm_speak=True,
            )

        answer_res: dict[str, Any] | None = None
        if wait_for_answer_sec > 0:
            # Ensure live capture is listening so user can answer right from across the room!
            if self._active_capture_room != room_id:
                self.start_capture(room_id, warm_nemotron=True)
            ev = threading.Event()
            with self._lock:
                self._pending_questions[room_id] = {"event": ev, "prompt": prompt_text, "answer": None}
            ev.wait(timeout=min(120.0, float(wait_for_answer_sec)))
            with self._lock:
                entry = self._pending_questions.pop(room_id, None)
            answer_res = (entry or {}).get("answer") or {"answered": False, "timeout_sec": wait_for_answer_sec}

        return {
            "ok": True,
            "room_id": room_id,
            "presence": presence,
            "volume": vol_info,
            "toast": toast_res,
            "speech": speak_res,
            "answer": answer_res,
        }

    def _handle_ai_turn_reaction(self, room_id: str, utt: dict[str, Any], is_direct_text: bool) -> None:
        room = self.vault.get_room(room_id)
        if not room:
            return
        vb_mode = str(room.get("voice_brain_mode") or "both")
        if vb_mode in ("off", "mcp_agent_only"):
            return

        participants = self.vault.list_participants(room_id, active_only=True)
        ai_parts = [p for p in participants if p.get("is_ai")]
        ai_names = [str(p["display_name"]) for p in ai_parts] or ["Kit"]

        if not should_ai_respond(
            ai_mode=str(room["ai_mode"]),
            text=str(utt["text"]),
            identity_names=ai_names,
            is_direct_text=is_direct_text,
        ):
            return

        # Choose target AI identity (prefer one explicitly named in the utterance, else first room AI)
        chosen = ai_parts[0] if ai_parts else None
        low = str(utt["text"]).lower()
        for ap in ai_parts:
            short = str(ap["display_name"]).split("(")[0].strip().lower()
            if short and short in low:
                chosen = ap
                break
        identity_id = str(chosen["identity_id"]) if chosen and chosen.get("identity_id") else ""
        ident = get_identity(identity_id) if identity_id else get_identity()
        ident_name = str(ident["display_name"]) if ident else (str(chosen["display_name"]) if chosen else "AI Assistant")
        sys_prompt = str(ident.get("system_prompt") or "") if ident else ""

        # Optional quick neutral receipt cue (e.g., "Mm-hm.") before thinking
        receipt = str(room.get("receipt_cue") or "").strip()
        if receipt and room["ai_mode"] == "live_conversational":
            self.speak_in_room(
                room_id=room_id,
                text=receipt,
                identity_id=identity_id,
                tts_engine="kokoro",
                dry_run=False,
                confirm_speak=True,
                record_transcript=False,
            )

        recent = self.vault.list_utterances(room_id, limit=12)
        gen = self.brain.generate_reply(
            speaker_name=str(utt["speaker_name"]),
            speaker_role=str(utt["speaker_role"]),
            text=str(utt["text"]),
            recent_turns=recent,
            identity_name=ident_name,
            system_prompt=sys_prompt,
        )
        if not gen.get("ok") or not gen.get("reply"):
            return

        reply_text = str(gen["reply"])
        if room["ai_mode"] == "whisper_approval":
            item = self.vault.enqueue_speech(
                room_id=room_id,
                text=reply_text,
                identity_id=identity_id or (str(ident["identity_id"]) if ident else ""),
                speaker_name=ident_name,
                owner_agent=str(gen.get("source") or "voice_brain"),
                tts_engine=str(ident.get("tts_engine") or "auto") if ident else "auto",
            )
            self.events.publish(room_id, "queue_update", {"item": item, "action": "enqueued"})
            return

        self.speak_in_room(
            room_id=room_id,
            text=reply_text,
            identity_id=identity_id or (str(ident["identity_id"]) if ident else ""),
            tts_engine=str(ident.get("tts_engine") or "auto") if ident else "auto",
            dry_run=False,
            confirm_speak=True,
        )

    # ── Bidirectional AI Speech + Synchronized Video Lip-Sync ──────────────

    def speak_in_room(
        self,
        *,
        room_id: str,
        text: str,
        identity_id: str = "",
        tts_engine: str = "auto",
        speech_id: str = "",
        interrupt_user: bool = False,
        owner_agent: str = "",
        dry_run: bool = False,
        confirm_speak: bool = False,
        play_locally: bool = True,
        record_transcript: bool = True,
    ) -> dict[str, Any]:
        room = self.vault.get_room(room_id)
        if not room:
            raise ValueError(f"Room not found: {room_id}")
        clean = str(text or "").strip()
        if not clean:
            raise ValueError("Speech text is empty.")

        ident = get_identity(identity_id) if identity_id else get_identity()
        iid = str(ident["identity_id"]) if ident else (identity_id or "ai")
        speaker_name = str(ident["display_name"]) if ident else "AI Assistant"
        voice_profile = str(ident.get("voice_profile") or "") if ident else ""
        kokoro_voice = str(ident.get("kokoro_voice") or "af_heart") if ident else "af_heart"
        magpie_voice = str(ident.get("magpie_voice") or "Aria") if ident else "Aria"
        sid = speech_id or f"sp-{uuid.uuid4().hex[:10]}"

        # Stage into whisper queue if dry_run=True or room is in whisper_approval without confirm_speak
        if dry_run or (room["ai_mode"] == "whisper_approval" and not confirm_speak):
            item = self.vault.enqueue_speech(
                room_id=room_id,
                text=clean,
                identity_id=iid,
                speaker_name=speaker_name,
                owner_agent=owner_agent,
                tts_engine=tts_engine,
                interrupt_user=interrupt_user,
                speech_id=sid,
            )
            self.events.publish(room_id, "queue_update", {"item": item, "action": "staged"})
            return {
                "ok": True,
                "status": "staged_in_queue",
                "speech_id": sid,
                "queue_item": item,
            }

        wav_name = f"ai-{sid}.wav"
        wav_path = self.audio_dir / wav_name
        # Adaptive GPU-aware TTS selection: use ultra-fast zero-RTX Kokoro (~650ms) whenever RTX is busy,
        # and full locked voice profile / Magpie when discrete RTX GPU has headroom!
        effective_tts = str(tts_engine or "auto").strip().lower()
        if effective_tts == "auto":
            gpu_state = probe_gpu()
            if gpu_state.get("discrete_gpu_busy"):
                effective_tts = "kokoro"
        synth = synthesize_via_speech_daemon(
            clean,
            voice_profile=voice_profile,
            output_path=wav_path,
            audio_format="wav",
            tts_engine=effective_tts,
            kokoro_voice=kokoro_voice,
            magpie_voice=magpie_voice,
        )
        if not synth.get("ok"):
            return {"ok": False, "status": "tts_failed", "speech_id": sid, "error": synth.get("error", "TTS failed")}

        visemes = extract_viseme_timeline(wav_path, fps=24)
        audio_url = f"/api/v1/audio/{wav_name}"

        with self._speech_lock:
            with self._lock:
                self._speaking_state = {
                    "speaking": True,
                    "room_id": room_id,
                    "speech_id": sid,
                    "identity_id": iid,
                    "speaker_name": speaker_name,
                    "text": clean,
                    "audio_url": audio_url,
                    "visemes": visemes,
                    "engine": synth.get("engine", tts_engine),
                    "started_at": _now_iso(),
                }
            self.events.publish(room_id, "ai_speaking", dict(self._speaking_state))

            play_res: dict[str, Any] = {"ok": True, "interrupted": False, "duration_sec": visemes.get("duration_sec", 0.0)}
            if play_locally:
                play_res = self.player.play_wav(
                    wav_path,
                    speech_id=sid,
                    render_wave_id=self._render_wave_id,
                    gain=self._ai_volume_pct / 100.0,
                )

            with self._lock:
                if self._speaking_state.get("speech_id") == sid:
                    self._speaking_state = {"speaking": False, "room_id": room_id, "speech_id": ""}
                if record_transcript:
                    self._last_spoken_by_room[room_id] = {
                        "text": clean,
                        "wav_path": str(wav_path),
                        "identity_id": iid,
                        "speaker_name": speaker_name,
                        "engine": str(synth.get("engine") or effective_tts),
                        "speech_id": sid,
                        "spoken_at": _now_iso(),
                    }
            self.events.publish(
                room_id,
                "ai_stopped",
                {"speech_id": sid, "identity_id": iid, "interrupted": bool(play_res.get("interrupted"))},
            )

        utt = None
        if record_transcript:
            utt = self.vault.record_utterance(
                room_id=room_id,
                speaker_name=speaker_name,
                speaker_role="ai",
                is_ai=True,
                source_channel=f"ai:{synth.get('engine', 'tts')}",
                text=clean,
                audio_path=str(wav_path),
                tts_engine=str(synth.get("engine") or tts_engine),
                speech_id=sid,
                interrupted=bool(play_res.get("interrupted")),
                duration_sec=float(play_res.get("duration_sec") or visemes.get("duration_sec") or 0.0),
            )
            self.events.publish(room_id, "utterance_final", {"utterance": utt})

        return {
            "ok": True,
            "status": "spoken",
            "speech_id": sid,
            "identity_id": iid,
            "speaker_name": speaker_name,
            "engine": synth.get("engine", tts_engine),
            "interrupted": bool(play_res.get("interrupted")),
            "duration_sec": play_res.get("duration_sec", 0.0),
            "audio_url": audio_url,
            "utterance": utt,
        }

    def stop_speaking(self, *, room_id: str = "", speech_id: str = "", reason: str = "requested") -> dict[str, Any]:
        res = self.player.stop(speech_id=speech_id)
        target_room = room_id or str(self._speaking_state.get("room_id") or "")
        with self._lock:
            if res.get("stopped") or not speech_id:
                self._speaking_state = {"speaking": False, "room_id": target_room, "speech_id": ""}
        if target_room:
            self.events.publish(
                target_room,
                "ai_stopped",
                {"speech_id": speech_id or res.get("speech_id", ""), "interrupted": True, "reason": reason},
            )
        return {**res, "reason": reason}

    def approve_queue_item(self, room_id: str, item_id: str, *, edited_text: str | None = None) -> dict[str, Any]:
        item = self.vault.update_speech_queue_item(item_id, status="approved", text=edited_text)
        if not item:
            raise ValueError(f"Queue item not found: {item_id}")
        self.events.publish(room_id, "queue_update", {"item": item, "action": "approved"})
        return self.speak_in_room(
            room_id=room_id,
            text=str(item["text"]),
            identity_id=str(item.get("identity_id") or ""),
            tts_engine=str(item.get("tts_engine") or "auto"),
            speech_id=str(item.get("speech_id") or ""),
            confirm_speak=True,
            dry_run=False,
        )

    def shutdown(self) -> None:
        self.stop_capture()
        self.player.stop()
        self.nemotron.close()
        self.brain.stop()
