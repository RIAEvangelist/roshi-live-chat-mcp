"""Unit & integration tests for Roshi's Live Chat MCP (zero PII, synthetic fixtures only)."""

from __future__ import annotations

import io
import json
import math
import struct
import wave
from pathlib import Path

import pytest

from live_chat_mcp import (
    CANONICAL_HOSTNAME,
    CANONICAL_URL,
    DEFAULT_DASHBOARD_PORT,
    SERVICE_ID,
)
from live_chat_mcp.audio_capture import pcm16_rms_db, wav_bytes_to_pcm16_16k_mono, write_pcm16_wav
from live_chat_mcp.hosting import configure_hosting_mode, verify_bearer_token
from live_chat_mcp.identities import list_identities, remove_identity, upsert_identity
from live_chat_mcp.lipsync_engine import extract_viseme_timeline, prepare_avatar_assets
from live_chat_mcp.nemotron_engine import group_diarized_words
from live_chat_mcp.vault import LiveChatVault
from live_chat_mcp.voice_brain import should_ai_respond


def _make_sine_pcm16(seconds: float = 0.5, sample_rate: int = 16000, freq: float = 440.0, amp: float = 0.4) -> bytes:
    n = int(seconds * sample_rate)
    return b"".join(
        struct.pack("<h", int(max(-32767, min(32767, amp * 32767.0 * math.sin(2.0 * math.pi * freq * i / sample_rate)))))
        for i in range(n)
    )


def test_canonical_constants() -> None:
    assert SERVICE_ID == "roshi-live-chat-mcp"
    assert CANONICAL_HOSTNAME == "roshi.livechat.local"
    assert CANONICAL_URL == "https://roshi.livechat.local"
    assert DEFAULT_DASHBOARD_PORT >= 8814


def test_group_diarized_words_splits_multi_speaker_turns() -> None:
    words = [
        {"word": "Hello", "start_ms": 0, "end_ms": 200, "speaker": 0},
        {"word": "everyone", "start_ms": 210, "end_ms": 500, "speaker": 0},
        {"word": "Hi", "start_ms": 600, "end_ms": 800, "speaker": 1},
        {"word": "there", "start_ms": 810, "end_ms": 1100, "speaker": 1},
        {"word": "ready", "start_ms": 1200, "end_ms": 1500, "speaker": 0},
    ]
    turns = group_diarized_words(words)
    assert len(turns) == 3
    assert turns[0]["diar_cluster"] == "D0"
    assert turns[0]["text"] == "Hello everyone"
    assert turns[1]["diar_cluster"] == "D1"
    assert turns[1]["text"] == "Hi there"
    assert turns[2]["diar_cluster"] == "D0"
    assert turns[2]["text"] == "ready"


def test_audio_rms_and_wav_resampler(tmp_path: Path) -> None:
    silence = b"\x00\x00" * 800
    assert pcm16_rms_db(silence) <= -90.0

    tone = _make_sine_pcm16(0.25, sample_rate=16000, amp=0.5)
    assert pcm16_rms_db(tone) > -15.0

    # 48 kHz stereo WAV -> 16 kHz mono PCM16
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        mono48 = _make_sine_pcm16(0.2, sample_rate=48000, amp=0.3)
        stereo = b"".join(mono48[i : i + 2] * 2 for i in range(0, len(mono48), 2))
        wf.writeframes(stereo)
    pcm16k = wav_bytes_to_pcm16_16k_mono(buf.getvalue())
    assert 5000 < len(pcm16k) < 7500

    wav_path = write_pcm16_wav(tmp_path / "tone.wav", tone, sample_rate=16000)
    vis = extract_viseme_timeline(wav_path, fps=20)
    assert vis["duration_sec"] >= 0.2
    assert len(vis["frames"]) >= 4
    assert max(f["open"] for f in vis["frames"]) > 0.3


def test_vault_rooms_participants_relabel_search_export(tmp_path: Path) -> None:
    vault = LiveChatVault(vault_dir=tmp_path / "vault")
    room = vault.create_room(
        title="Test Table Room",
        audio_mode="hybrid",
        ai_mode="whisper_approval",
        voice_brain_mode="both",
        radio_mode=False,
    )
    rid = room["room_id"]
    assert room["audio_mode"] == "hybrid"

    p1 = vault.upsert_participant(
        room_id=rid,
        display_name="Alex Doe",
        role="supervisor",
        source_type="dedicated_mic",
        mic_device_id="2",
        mic_device_name="USB Lavalier 1",
    )
    assert p1["mic_device_id"] == "2"

    u1 = vault.record_utterance(
        room_id=rid,
        speaker_name="Speaker 1",
        speaker_role="participant",
        raw_diar_cluster="D0",
        text="Let us check the schedule for Saturday.",
    )
    u2 = vault.record_utterance(
        room_id=rid,
        speaker_name="Alex Doe",
        speaker_role="supervisor",
        participant_id=p1["participant_id"],
        source_channel="mic:2",
        text="Sounds great, we are all set.",
    )
    assert u1["seq"] == 1
    assert u2["seq"] == 2

    relabel = vault.relabel_speaker(room_id=rid, diar_cluster="D0", new_name="Jordan Smith", new_role="host")
    assert relabel["updated_count"] == 1
    assert vault.resolve_speaker_for_cluster(rid, "D0")[1] == "Jordan Smith"

    hits = vault.search_utterances("Saturday", room_id=rid)
    assert len(hits) == 1
    assert hits[0]["speaker_name"] == "Jordan Smith"

    bundle = vault.export_room_bundle(rid, output_dir=tmp_path / "exports")
    assert bundle["ok"] is True
    assert Path(bundle["files"]["md"]).is_file()
    assert Path(bundle["files"]["json"]).is_file()
    assert Path(bundle["files"]["srt"]).is_file()
    manifest = json.loads(Path(bundle["manifest_path"]).read_text(encoding="utf-8"))
    assert len(manifest["files"]["transcript.md"]["sha256"]) == 64


def test_voice_brain_trigger_modes() -> None:
    assert should_ai_respond(ai_mode="listen_and_transcribe", text="Hey Kit!", identity_names=["Kit"]) is False
    assert should_ai_respond(ai_mode="live_conversational", text="Hello room", identity_names=["Kit"]) is True
    assert should_ai_respond(ai_mode="wake_word_or_direct", text="Just talking to Alex", identity_names=["Kit"]) is False
    assert should_ai_respond(ai_mode="wake_word_or_direct", text="Hey Kit, can you summarize?", identity_names=["Kit"]) is True


def test_identities_and_avatar_prep(tmp_path: Path) -> None:
    from PIL import Image

    cfg_dir = tmp_path / "state"
    img_path = tmp_path / "avatar.png"
    Image.new("RGB", (600, 600), color=(30, 80, 140)).save(img_path)

    rec = upsert_identity(
        identity_id="test-ai",
        display_name="Test AI",
        voice_profile="test-voice",
        avatar_image_path=str(img_path),
        config_dir=cfg_dir,
    )
    assert rec["identity_id"] == "test-ai"
    prep = prepare_avatar_assets("test-ai", img_path, avatars_dir=tmp_path / "avatars")
    assert prep["ok"] is True
    assert Path(prep["portrait_480x360"]).is_file()

    listing = list_identities(config_dir=cfg_dir, auto_sync_meet=False)
    assert listing["count"] == 1
    assert remove_identity("test-ai", config_dir=cfg_dir) is True


def test_hosting_local_only_and_intranet_token(tmp_path: Path) -> None:
    st_dir = tmp_path / "state"
    st = configure_hosting_mode("local_only", state_dir=st_dir, sync_server_manager=False)
    assert st["mode"] == "local_only"
    assert st["bind_host"] == "127.0.0.1"

    st_lan = configure_hosting_mode("intranet", state_dir=st_dir, sync_server_manager=False)
    assert st_lan["mode"] == "intranet"
    assert st_lan["token_configured"] is True
    assert "rsh_" in st_lan["token_preview"]
    assert verify_bearer_token("wrong", state_dir=st_dir) is False


def test_dashboard_http_server_health_and_rooms(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import urllib.request
    from live_chat_mcp import dashboard

    monkeypatch.setenv("ROSHI_LIVE_CHAT_HOME", str(tmp_path / "live-chat-home"))
    monkeypatch.setattr(dashboard, "register_with_server_manager", lambda **kw: {"registered": False})
    dashboard._GLOBAL_MANAGER = None
    res = dashboard.start_dashboard_server(port=0, background=True)
    try:
        assert res["ok"] is True
        port = res["port"]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/health", timeout=3) as r:
            health = json.loads(r.read().decode("utf-8"))
        assert health["status"] == "ok"
        assert health["service"] == SERVICE_ID
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/rooms", timeout=3) as r:
            rooms = json.loads(r.read().decode("utf-8"))
        assert len(rooms["rooms"]) >= 1
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/join", timeout=3) as r:
            join_html = r.read().decode("utf-8")
        assert "Join Roshi Live Chat" in join_html
    finally:
        dashboard.stop_dashboard_server()
        dashboard._GLOBAL_MANAGER = None


def test_voice_commands_and_viseme_labels(tmp_path: Path) -> None:
    from live_chat_mcp.presence_and_volume import detect_room_voice_command, get_system_volume

    cmd_rep = detect_room_voice_command("Hey, I couldn't hear you, can you repeat that?")
    assert cmd_rep is not None and cmd_rep["command"] == "repeat" and cmd_rep["boost_volume"] is True
    assert detect_room_voice_command("Louder please")["command"] == "volume_up"
    assert detect_room_voice_command("A little quieter")["command"] == "volume_down"
    assert detect_room_voice_command("stop")["command"] == "stop_speaking"
    assert detect_room_voice_command("Let us talk about tomorrow's schedule.") is None

    vol = get_system_volume()
    assert "supported" in vol

    tone = _make_sine_pcm16(0.25, sample_rate=16000, amp=0.6)
    wav_p = write_pcm16_wav(tmp_path / "vis.wav", tone, sample_rate=16000)
    vis = extract_viseme_timeline(wav_p, fps=24)
    assert any(f.get("viseme") in ("AA", "OH", "EE", "MM") for f in vis["frames"])
