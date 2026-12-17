"""SHA-256 verified SQLite FTS5 Live Room & Transcript Vault for Roshi's Live Chat MCP.

Stores:
  - `rooms`: multi-person & multi-AI live rooms with controllable audio/AI/brain/radio modes
  - `participants`: humans (bound to physical mic channels, LAN sessions, or Nemotron diarization clusters) & AIs
  - `utterances`: finalized spoken & text turns with word-level timestamps, raw diarization cluster, audio SHA-256
  - `speech_queue`: whisper-approval queue & FIFO multi-agent speech turn queue
  - `utterances_fts`: FTS5 full-text search across every room and speaker
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any

from . import AI_PARTICIPATION_MODES, ROOM_AUDIO_MODES, VOICE_BRAIN_MODES
from .config import ensure_private_dir, get_default_exports_dir, get_default_vault_dir

_LOCK = threading.Lock()


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _format_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


class LiveChatVault:
    """Thread-safe SQLite FTS5 vault for live chat rooms, participants, transcripts, and speech queues."""

    def __init__(self, vault_dir: Path | None = None) -> None:
        self.vault_dir = ensure_private_dir(Path(vault_dir or get_default_vault_dir()))
        self.db_path = self.vault_dir / "live_chat_vault.db"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self) -> None:
        with _LOCK, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS rooms (
                    room_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    audio_mode TEXT NOT NULL DEFAULT 'hybrid',
                    ai_mode TEXT NOT NULL DEFAULT 'live_conversational',
                    voice_brain_mode TEXT NOT NULL DEFAULT 'both',
                    radio_mode INTEGER NOT NULL DEFAULT 0,
                    aec_enabled INTEGER NOT NULL DEFAULT 1,
                    barge_in_enabled INTEGER NOT NULL DEFAULT 1,
                    silence_ms INTEGER NOT NULL DEFAULT 800,
                    receipt_cue TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'idle',
                    settings_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS participants (
                    participant_id TEXT PRIMARY KEY,
                    room_id TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'participant',
                    is_ai INTEGER NOT NULL DEFAULT 0,
                    identity_id TEXT NOT NULL DEFAULT '',
                    source_type TEXT NOT NULL DEFAULT 'shared_mic',
                    mic_device_id TEXT NOT NULL DEFAULT '',
                    mic_device_name TEXT NOT NULL DEFAULT '',
                    diar_cluster TEXT NOT NULL DEFAULT '',
                    lan_session_id TEXT NOT NULL DEFAULT '',
                    accent_color TEXT NOT NULL DEFAULT '#38bdf8',
                    muted INTEGER NOT NULL DEFAULT 0,
                    active INTEGER NOT NULL DEFAULT 1,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    joined_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (room_id) REFERENCES rooms(room_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_participants_room ON participants(room_id);

                CREATE TABLE IF NOT EXISTS utterances (
                    utterance_id TEXT PRIMARY KEY,
                    room_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    participant_id TEXT NOT NULL DEFAULT '',
                    speaker_name TEXT NOT NULL,
                    speaker_role TEXT NOT NULL DEFAULT 'participant',
                    is_ai INTEGER NOT NULL DEFAULT 0,
                    source_channel TEXT NOT NULL DEFAULT 'shared_mic',
                    raw_diar_cluster TEXT NOT NULL DEFAULT '',
                    text TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    words_json TEXT NOT NULL DEFAULT '[]',
                    audio_path TEXT NOT NULL DEFAULT '',
                    audio_sha256 TEXT NOT NULL DEFAULT '',
                    tts_engine TEXT NOT NULL DEFAULT '',
                    speech_id TEXT NOT NULL DEFAULT '',
                    interrupted INTEGER NOT NULL DEFAULT 0,
                    duration_sec REAL NOT NULL DEFAULT 0.0,
                    started_at TEXT NOT NULL,
                    ended_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (room_id) REFERENCES rooms(room_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_utterances_room_seq ON utterances(room_id, seq);

                CREATE TABLE IF NOT EXISTS speech_queue (
                    item_id TEXT PRIMARY KEY,
                    room_id TEXT NOT NULL,
                    speech_id TEXT NOT NULL,
                    identity_id TEXT NOT NULL DEFAULT '',
                    speaker_name TEXT NOT NULL DEFAULT 'AI',
                    owner_agent TEXT NOT NULL DEFAULT '',
                    text TEXT NOT NULL,
                    tts_engine TEXT NOT NULL DEFAULT 'auto',
                    interrupt_user INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'queued',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (room_id) REFERENCES rooms(room_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_speech_queue_room ON speech_queue(room_id, status);

                CREATE VIRTUAL TABLE IF NOT EXISTS utterances_fts USING fts5(
                    utterance_id UNINDEXED,
                    room_id UNINDEXED,
                    speaker_name,
                    speaker_role,
                    text,
                    tokenize='unicode61'
                );
                """
            )

    @staticmethod
    def _row_to_room(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["radio_mode"] = bool(d["radio_mode"])
        d["aec_enabled"] = bool(d["aec_enabled"])
        d["barge_in_enabled"] = bool(d["barge_in_enabled"])
        try:
            d["settings"] = json.loads(d.pop("settings_json") or "{}")
        except Exception:
            d["settings"] = {}
        return d

    @staticmethod
    def _row_to_participant(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["is_ai"] = bool(d["is_ai"])
        d["muted"] = bool(d["muted"])
        d["active"] = bool(d["active"])
        try:
            d["metadata"] = json.loads(d.pop("metadata_json") or "{}")
        except Exception:
            d["metadata"] = {}
        return d

    @staticmethod
    def _row_to_utterance(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["is_ai"] = bool(d["is_ai"])
        d["interrupted"] = bool(d["interrupted"])
        try:
            d["words"] = json.loads(d.pop("words_json") or "[]")
        except Exception:
            d["words"] = []
        return d

    # ── Rooms ───────────────────────────────────────────────────────────────

    def create_room(
        self,
        *,
        title: str,
        description: str = "",
        audio_mode: str = "hybrid",
        ai_mode: str = "live_conversational",
        voice_brain_mode: str = "both",
        radio_mode: bool = False,
        aec_enabled: bool = True,
        barge_in_enabled: bool = True,
        silence_ms: int = 800,
        receipt_cue: str = "",
        room_id: str = "",
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        rid = (room_id or f"room-{uuid.uuid4().hex[:8]}").strip()
        amode = audio_mode if audio_mode in ROOM_AUDIO_MODES else "hybrid"
        aimode = ai_mode if ai_mode in AI_PARTICIPATION_MODES else "live_conversational"
        vbmode = voice_brain_mode if voice_brain_mode in VOICE_BRAIN_MODES else "both"
        now = _now_iso()
        with _LOCK, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO rooms (
                    room_id, title, description, audio_mode, ai_mode, voice_brain_mode,
                    radio_mode, aec_enabled, barge_in_enabled, silence_ms, receipt_cue,
                    status, settings_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'idle', ?, ?, ?)
                """,
                (
                    rid,
                    (title or "Live Sanctuary Room").strip(),
                    (description or "").strip(),
                    amode,
                    aimode,
                    vbmode,
                    int(bool(radio_mode)),
                    int(bool(aec_enabled)),
                    int(bool(barge_in_enabled)),
                    max(250, min(15000, int(silence_ms))),
                    str(receipt_cue or "").strip(),
                    json.dumps(settings or {}),
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM rooms WHERE room_id = ?", (rid,)).fetchone()
        return self._row_to_room(row)

    def get_room(self, room_id: str) -> dict[str, Any] | None:
        with _LOCK, self._connect() as conn:
            row = conn.execute("SELECT * FROM rooms WHERE room_id = ?", (room_id,)).fetchone()
        return self._row_to_room(row) if row else None

    def list_rooms(self, limit: int = 50) -> list[dict[str, Any]]:
        with _LOCK, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT r.*,
                       (SELECT COUNT(*) FROM participants p WHERE p.room_id = r.room_id AND p.active = 1) AS participant_count,
                       (SELECT COUNT(*) FROM utterances u WHERE u.room_id = r.room_id) AS utterance_count
                FROM rooms r
                ORDER BY r.updated_at DESC
                LIMIT ?
                """,
                (max(1, min(200, int(limit))),),
            ).fetchall()
        out = []
        for r in rows:
            d = self._row_to_room(r)
            out.append(d)
        return out

    def update_room(self, room_id: str, **updates: Any) -> dict[str, Any] | None:
        allowed = {
            "title",
            "description",
            "audio_mode",
            "ai_mode",
            "voice_brain_mode",
            "radio_mode",
            "aec_enabled",
            "barge_in_enabled",
            "silence_ms",
            "receipt_cue",
            "status",
            "settings",
        }
        sets: list[str] = []
        vals: list[Any] = []
        for k, v in updates.items():
            if k not in allowed or v is None:
                continue
            if k == "audio_mode" and v not in ROOM_AUDIO_MODES:
                continue
            if k == "ai_mode" and v not in AI_PARTICIPATION_MODES:
                continue
            if k == "voice_brain_mode" and v not in VOICE_BRAIN_MODES:
                continue
            if k in ("radio_mode", "aec_enabled", "barge_in_enabled"):
                sets.append(f"{k} = ?")
                vals.append(int(bool(v)))
            elif k == "silence_ms":
                sets.append("silence_ms = ?")
                vals.append(max(250, min(15000, int(v))))
            elif k == "settings":
                sets.append("settings_json = ?")
                vals.append(json.dumps(v if isinstance(v, dict) else {}))
            else:
                sets.append(f"{k} = ?")
                vals.append(str(v))
        if not sets:
            return self.get_room(room_id)
        sets.append("updated_at = ?")
        vals.append(_now_iso())
        vals.append(room_id)
        with _LOCK, self._connect() as conn:
            conn.execute(f"UPDATE rooms SET {', '.join(sets)} WHERE room_id = ?", vals)
            row = conn.execute("SELECT * FROM rooms WHERE room_id = ?", (room_id,)).fetchone()
        return self._row_to_room(row) if row else None

    def delete_room(self, room_id: str) -> bool:
        with _LOCK, self._connect() as conn:
            conn.execute("DELETE FROM utterances_fts WHERE room_id = ?", (room_id,))
            cur = conn.execute("DELETE FROM rooms WHERE room_id = ?", (room_id,))
            return cur.rowcount > 0

    # ── Participants ────────────────────────────────────────────────────────

    def upsert_participant(
        self,
        *,
        room_id: str,
        display_name: str,
        participant_id: str = "",
        role: str = "participant",
        is_ai: bool = False,
        identity_id: str = "",
        source_type: str = "shared_mic",
        mic_device_id: str = "",
        mic_device_name: str = "",
        diar_cluster: str = "",
        lan_session_id: str = "",
        accent_color: str = "#38bdf8",
        muted: bool = False,
        active: bool = True,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        pid = (participant_id or f"p-{uuid.uuid4().hex[:8]}").strip()
        now = _now_iso()
        with _LOCK, self._connect() as conn:
            existing = conn.execute(
                "SELECT * FROM participants WHERE participant_id = ? AND room_id = ?",
                (pid, room_id),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE participants
                    SET display_name = ?, role = ?, is_ai = ?, identity_id = ?,
                        source_type = ?, mic_device_id = ?, mic_device_name = ?,
                        diar_cluster = ?, lan_session_id = ?, accent_color = ?,
                        muted = ?, active = ?, metadata_json = ?, updated_at = ?
                    WHERE participant_id = ? AND room_id = ?
                    """,
                    (
                        display_name.strip() or existing["display_name"],
                        role or existing["role"],
                        int(bool(is_ai)),
                        identity_id,
                        source_type,
                        mic_device_id,
                        mic_device_name,
                        diar_cluster,
                        lan_session_id,
                        accent_color or "#38bdf8",
                        int(bool(muted)),
                        int(bool(active)),
                        json.dumps(metadata or {}),
                        now,
                        pid,
                        room_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO participants (
                        participant_id, room_id, display_name, role, is_ai, identity_id,
                        source_type, mic_device_id, mic_device_name, diar_cluster,
                        lan_session_id, accent_color, muted, active, metadata_json,
                        joined_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pid,
                        room_id,
                        display_name.strip() or "Participant",
                        role or "participant",
                        int(bool(is_ai)),
                        identity_id,
                        source_type,
                        mic_device_id,
                        mic_device_name,
                        diar_cluster,
                        lan_session_id,
                        accent_color or "#38bdf8",
                        int(bool(muted)),
                        int(bool(active)),
                        json.dumps(metadata or {}),
                        now,
                        now,
                    ),
                )
            conn.execute("UPDATE rooms SET updated_at = ? WHERE room_id = ?", (now, room_id))
            row = conn.execute("SELECT * FROM participants WHERE participant_id = ?", (pid,)).fetchone()
        return self._row_to_participant(row)

    def list_participants(self, room_id: str, active_only: bool = False) -> list[dict[str, Any]]:
        q = "SELECT * FROM participants WHERE room_id = ?"
        if active_only:
            q += " AND active = 1"
        q += " ORDER BY is_ai DESC, joined_at ASC"
        with _LOCK, self._connect() as conn:
            rows = conn.execute(q, (room_id,)).fetchall()
        return [self._row_to_participant(r) for r in rows]

    def remove_participant(self, room_id: str, participant_id: str) -> bool:
        with _LOCK, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM participants WHERE room_id = ? AND participant_id = ?",
                (room_id, participant_id),
            )
            return cur.rowcount > 0

    def bind_diarization_cluster(self, room_id: str, diar_cluster: str, display_name: str, role: str = "participant") -> dict[str, Any]:
        cluster = str(diar_cluster or "").strip().upper()
        if cluster.isdigit():
            cluster = f"D{cluster}"
        with _LOCK, self._connect() as conn:
            existing = conn.execute(
                "SELECT * FROM participants WHERE room_id = ? AND diar_cluster = ?",
                (room_id, cluster),
            ).fetchone()
        if existing:
            return self.upsert_participant(
                room_id=room_id,
                participant_id=existing["participant_id"],
                display_name=display_name,
                role=role or existing["role"],
                is_ai=False,
                source_type=existing["source_type"],
                mic_device_id=existing["mic_device_id"],
                mic_device_name=existing["mic_device_name"],
                diar_cluster=cluster,
                accent_color=existing["accent_color"],
                muted=bool(existing["muted"]),
                active=True,
            )
        palette = ("#38bdf8", "#d4a853", "#34d399", "#f472b6", "#a78bfa", "#fb923c")
        idx = sum(ord(c) for c in cluster) % len(palette)
        return self.upsert_participant(
            room_id=room_id,
            display_name=display_name,
            role=role,
            is_ai=False,
            source_type="shared_mic",
            diar_cluster=cluster,
            accent_color=palette[idx],
        )

    def resolve_speaker_for_cluster(self, room_id: str, diar_cluster: str) -> tuple[str, str, str]:
        cluster = str(diar_cluster or "").strip().upper()
        if cluster.isdigit():
            cluster = f"D{cluster}"
        if not cluster:
            return "", "Speaker", "participant"
        with _LOCK, self._connect() as conn:
            row = conn.execute(
                "SELECT participant_id, display_name, role FROM participants WHERE room_id = ? AND diar_cluster = ? LIMIT 1",
                (room_id, cluster),
            ).fetchone()
        if row:
            return str(row["participant_id"]), str(row["display_name"]), str(row["role"])
        num = cluster[1:] if cluster.startswith("D") and cluster[1:].isdigit() else cluster
        label = f"Speaker {int(num) + 1}" if str(num).isdigit() else f"Speaker {cluster}"
        return "", label, "participant"

    # ── Utterances ──────────────────────────────────────────────────────────

    def record_utterance(
        self,
        *,
        room_id: str,
        speaker_name: str,
        text: str,
        participant_id: str = "",
        speaker_role: str = "participant",
        is_ai: bool = False,
        source_channel: str = "shared_mic",
        raw_diar_cluster: str = "",
        words: list[dict[str, Any]] | None = None,
        audio_path: str = "",
        tts_engine: str = "",
        speech_id: str = "",
        interrupted: bool = False,
        duration_sec: float = 0.0,
        started_at: str = "",
        ended_at: str = "",
    ) -> dict[str, Any]:
        uid = f"utt-{uuid.uuid4().hex[:10]}"
        now = _now_iso()
        s_at = started_at or now
        e_at = ended_at or now
        audio_sha = ""
        if audio_path:
            p = Path(audio_path)
            if p.is_file():
                try:
                    audio_sha = _sha256_file(p)
                except OSError:
                    audio_sha = ""
        clean_text = str(text or "").strip()
        with _LOCK, self._connect() as conn:
            row_seq = conn.execute(
                "SELECT COALESCE(MAX(seq), 0) AS max_seq FROM utterances WHERE room_id = ?",
                (room_id,),
            ).fetchone()
            next_seq = int(row_seq["max_seq"]) + 1
            conn.execute(
                """
                INSERT INTO utterances (
                    utterance_id, room_id, seq, participant_id, speaker_name, speaker_role,
                    is_ai, source_channel, raw_diar_cluster, text, raw_text, words_json,
                    audio_path, audio_sha256, tts_engine, speech_id, interrupted,
                    duration_sec, started_at, ended_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid,
                    room_id,
                    next_seq,
                    participant_id,
                    speaker_name.strip() or "Speaker",
                    speaker_role or "participant",
                    int(bool(is_ai)),
                    source_channel,
                    raw_diar_cluster,
                    clean_text,
                    clean_text,
                    json.dumps(words or []),
                    audio_path,
                    audio_sha,
                    tts_engine,
                    speech_id,
                    int(bool(interrupted)),
                    float(duration_sec or 0.0),
                    s_at,
                    e_at,
                    now,
                ),
            )
            conn.execute(
                "INSERT INTO utterances_fts (utterance_id, room_id, speaker_name, speaker_role, text) VALUES (?, ?, ?, ?, ?)",
                (uid, room_id, speaker_name.strip() or "Speaker", speaker_role or "participant", clean_text),
            )
            conn.execute("UPDATE rooms SET updated_at = ? WHERE room_id = ?", (now, room_id))
            row = conn.execute("SELECT * FROM utterances WHERE utterance_id = ?", (uid,)).fetchone()
        return self._row_to_utterance(row)

    def list_utterances(
        self,
        room_id: str,
        *,
        since_seq: int = 0,
        limit: int = 200,
        speaker: str = "",
    ) -> list[dict[str, Any]]:
        clauses = ["room_id = ?", "seq > ?"]
        params: list[Any] = [room_id, int(since_seq)]
        if speaker:
            clauses.append("LOWER(speaker_name) LIKE ?")
            params.append(f"%{speaker.strip().lower()}%")
        params.append(max(1, min(1000, int(limit))))
        with _LOCK, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM utterances WHERE {' AND '.join(clauses)} ORDER BY seq ASC LIMIT ?",
                params,
            ).fetchall()
        return [self._row_to_utterance(r) for r in rows]

    def relabel_speaker(
        self,
        *,
        room_id: str,
        new_name: str,
        new_role: str = "",
        diar_cluster: str = "",
        utterance_id: str = "",
    ) -> dict[str, Any]:
        """Non-destructively relabel a speaker cluster or single utterance (preserves raw_diar_cluster/raw_text)."""
        clean_name = str(new_name or "").strip()
        if not clean_name:
            raise ValueError("new_name is required.")
        updated_ids: list[str] = []
        with _LOCK, self._connect() as conn:
            if utterance_id:
                rows = conn.execute(
                    "SELECT utterance_id, speaker_role, text FROM utterances WHERE room_id = ? AND utterance_id = ?",
                    (room_id, utterance_id),
                ).fetchall()
            elif diar_cluster:
                cluster = diar_cluster.strip().upper()
                if cluster.isdigit():
                    cluster = f"D{cluster}"
                rows = conn.execute(
                    "SELECT utterance_id, speaker_role, text FROM utterances WHERE room_id = ? AND raw_diar_cluster = ?",
                    (room_id, cluster),
                ).fetchall()
            else:
                raise ValueError("Provide either diar_cluster or utterance_id.")

            for row in rows:
                uid = str(row["utterance_id"])
                role = new_role.strip() or str(row["speaker_role"])
                conn.execute(
                    "UPDATE utterances SET speaker_name = ?, speaker_role = ? WHERE utterance_id = ?",
                    (clean_name, role, uid),
                )
                conn.execute("DELETE FROM utterances_fts WHERE utterance_id = ?", (uid,))
                conn.execute(
                    "INSERT INTO utterances_fts (utterance_id, room_id, speaker_name, speaker_role, text) VALUES (?, ?, ?, ?, ?)",
                    (uid, room_id, clean_name, role, str(row["text"])),
                )
                updated_ids.append(uid)

        participant = None
        if diar_cluster:
            participant = self.bind_diarization_cluster(room_id, diar_cluster, clean_name, role=new_role or "participant")

        return {
            "updated_count": len(updated_ids),
            "updated_utterance_ids": updated_ids,
            "new_name": clean_name,
            "diar_cluster": diar_cluster,
            "participant": participant,
        }

    def search_utterances(self, query: str, *, room_id: str = "", limit: int = 40) -> list[dict[str, Any]]:
        q = str(query or "").strip()
        if not q:
            return []
        with _LOCK, self._connect() as conn:
            try:
                if room_id:
                    rows = conn.execute(
                        """
                        SELECT u.* FROM utterances_fts f
                        JOIN utterances u ON u.utterance_id = f.utterance_id
                        WHERE utterances_fts MATCH ? AND u.room_id = ?
                        ORDER BY rank LIMIT ?
                        """,
                        (q, room_id, max(1, min(200, int(limit)))),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT u.* FROM utterances_fts f
                        JOIN utterances u ON u.utterance_id = f.utterance_id
                        WHERE utterances_fts MATCH ?
                        ORDER BY rank LIMIT ?
                        """,
                        (q, max(1, min(200, int(limit)))),
                    ).fetchall()
            except sqlite3.OperationalError:
                like = f"%{q.lower()}%"
                if room_id:
                    rows = conn.execute(
                        "SELECT * FROM utterances WHERE room_id = ? AND (LOWER(text) LIKE ? OR LOWER(speaker_name) LIKE ?) ORDER BY created_at DESC LIMIT ?",
                        (room_id, like, like, max(1, min(200, int(limit)))),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM utterances WHERE LOWER(text) LIKE ? OR LOWER(speaker_name) LIKE ? ORDER BY created_at DESC LIMIT ?",
                        (like, like, max(1, min(200, int(limit)))),
                    ).fetchall()
        return [self._row_to_utterance(r) for r in rows]

    # ── Speech Queue (Whisper Approval + FIFO Multi-Agent Queue) ────────────

    def enqueue_speech(
        self,
        *,
        room_id: str,
        text: str,
        identity_id: str = "",
        speaker_name: str = "AI",
        owner_agent: str = "",
        tts_engine: str = "auto",
        interrupt_user: bool = False,
        speech_id: str = "",
    ) -> dict[str, Any]:
        iid = f"sq-{uuid.uuid4().hex[:8]}"
        sid = speech_id or f"sp-{uuid.uuid4().hex[:10]}"
        now = _now_iso()
        with _LOCK, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO speech_queue (
                    item_id, room_id, speech_id, identity_id, speaker_name, owner_agent,
                    text, tts_engine, interrupt_user, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'queued', ?, ?)
                """,
                (
                    iid,
                    room_id,
                    sid,
                    identity_id,
                    speaker_name,
                    owner_agent,
                    text.strip(),
                    tts_engine or "auto",
                    int(bool(interrupt_user)),
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM speech_queue WHERE item_id = ?", (iid,)).fetchone()
        d = dict(row)
        d["interrupt_user"] = bool(d["interrupt_user"])
        return d

    def list_speech_queue(self, room_id: str, *, status: str = "queued") -> list[dict[str, Any]]:
        with _LOCK, self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM speech_queue WHERE room_id = ? AND status = ? ORDER BY created_at ASC",
                    (room_id, status),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM speech_queue WHERE room_id = ? ORDER BY created_at DESC LIMIT 100",
                    (room_id,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["interrupt_user"] = bool(d["interrupt_user"])
            out.append(d)
        return out

    def update_speech_queue_item(self, item_id: str, *, status: str, text: str | None = None) -> dict[str, Any] | None:
        now = _now_iso()
        with _LOCK, self._connect() as conn:
            if text is not None:
                conn.execute(
                    "UPDATE speech_queue SET status = ?, text = ?, updated_at = ? WHERE item_id = ?",
                    (status, text.strip(), now, item_id),
                )
            else:
                conn.execute(
                    "UPDATE speech_queue SET status = ?, updated_at = ? WHERE item_id = ?",
                    (status, now, item_id),
                )
            row = conn.execute("SELECT * FROM speech_queue WHERE item_id = ?", (item_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["interrupt_user"] = bool(d["interrupt_user"])
        return d

    # ── SHA-256 Verified Export Bundle ──────────────────────────────────────

    def export_room_bundle(self, room_id: str, *, output_dir: Path | None = None) -> dict[str, Any]:
        room = self.get_room(room_id)
        if not room:
            raise ValueError(f"Room not found: {room_id}")
        participants = self.list_participants(room_id)
        utterances = self.list_utterances(room_id, limit=10000)

        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
        base_dir = ensure_private_dir(Path(output_dir or get_default_exports_dir()) / f"{room_id}_{stamp}")

        # 1. Markdown Transcript
        md_lines = [
            f"# {room['title']}",
            "",
            f"- **Room ID:** `{room['room_id']}`",
            f"- **Audio Mode:** `{room['audio_mode']}`",
            f"- **AI Mode:** `{room['ai_mode']}`",
            f"- **Created:** {room['created_at']}",
            f"- **Exported:** {_now_iso()}",
            f"- **Disclosure:** *UNOFFICIAL AUTOMATED TRANSCRIPT — NOT A CERTIFIED COURT REPORTER RECORD.*",
            "",
            "## Participants",
            "",
        ]
        for p in participants:
            tag = "AI" if p["is_ai"] else p["role"].title()
            bind = f" · cluster `{p['diar_cluster']}`" if p.get("diar_cluster") else ""
            mic = f" · mic `{p['mic_device_name']}`" if p.get("mic_device_name") else ""
            md_lines.append(f"- **{p['display_name']}** ({tag}{bind}{mic})")
        md_lines.extend(["", "## Transcript", ""])
        for u in utterances:
            ts = str(u.get("started_at") or "")[11:19]
            cluster = f" [{u['raw_diar_cluster']}]" if u.get("raw_diar_cluster") else ""
            md_lines.append(f"**[{ts}] {u['speaker_name']} ({u['speaker_role']}){cluster}:** {u['text']}")
            md_lines.append("")

        md_bytes = "\n".join(md_lines).encode("utf-8")
        md_path = base_dir / "transcript.md"
        md_path.write_bytes(md_bytes)

        # 2. JSON Archive
        json_obj = {
            "exported_at": _now_iso(),
            "disclosure": "UNOFFICIAL AUTOMATED TRANSCRIPT — NOT A CERTIFIED COURT REPORTER RECORD",
            "room": room,
            "participants": participants,
            "utterances": utterances,
        }
        json_bytes = (json.dumps(json_obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        json_path = base_dir / "transcript.json"
        json_path.write_bytes(json_bytes)

        # 3. SRT Subtitles
        srt_lines: list[str] = []
        cursor = 0.0
        for idx, u in enumerate(utterances, start=1):
            dur = max(1.2, float(u.get("duration_sec") or max(1.5, len(u["text"].split()) * 0.42)))
            srt_lines.append(str(idx))
            srt_lines.append(f"{_format_srt_ts(cursor)} --> {_format_srt_ts(cursor + dur)}")
            srt_lines.append(f"{u['speaker_name']}: {u['text']}")
            srt_lines.append("")
            cursor += dur + 0.15
        srt_bytes = "\n".join(srt_lines).encode("utf-8")
        srt_path = base_dir / "transcript.srt"
        srt_path.write_bytes(srt_bytes)

        # 4. SHA-256 Chain-of-Custody Manifest
        manifest = {
            "room_id": room_id,
            "exported_at": _now_iso(),
            "utterance_count": len(utterances),
            "files": {
                "transcript.md": {"bytes": len(md_bytes), "sha256": _sha256_bytes(md_bytes)},
                "transcript.json": {"bytes": len(json_bytes), "sha256": _sha256_bytes(json_bytes)},
                "transcript.srt": {"bytes": len(srt_bytes), "sha256": _sha256_bytes(srt_bytes)},
            },
        }
        manifest_path = base_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        return {
            "ok": True,
            "room_id": room_id,
            "bundle_dir": str(base_dir),
            "manifest_path": str(manifest_path),
            "files": {
                "md": str(md_path),
                "json": str(json_path),
                "srt": str(srt_path),
            },
            "sha256": {k: v["sha256"] for k, v in manifest["files"].items()},
            "utterance_count": len(utterances),
        }
