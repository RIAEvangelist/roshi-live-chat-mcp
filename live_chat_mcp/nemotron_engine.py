"""Persistent warm NVIDIA NeMo-Speech.cpp streaming ASR + Nemotron-3-Diarization engine.

Wraps the native `nemo_speech_asr_c.dll` / `libnemo_speech_asr_c.so` C ABI directly via `ctypes`
inside a single persistent GPU worker subprocess:
  - Loads `nemotron-3.5-asr-streaming-0.6b.q8_0.gguf` + `Nemotron-3-Diarization.q8_0.gguf` ONCE
    on the largest available NVIDIA GPU (no per-turn cold reload!).
  - Streams 16 kHz PCM16 frames in real time (`start_stream`, `push_pcm`, `force_endpoint`, `finish_stream`),
    yielding interim captions, word-level timestamps (`start_ms`, `end_ms`), and per-word
    Nemotron-3-Diarization speaker tags (`0, 1, 2, 3`).
  - Groups multi-speaker word sequences cleanly into distinct speaker turns (`group_diarized_words`)
    so shared room microphones separate multiple people seamlessly!
"""

from __future__ import annotations

import argparse
import array
import base64
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any, Callable

from .config import discover_nemo_speech_paths


def largest_nvidia_gpu() -> tuple[int, str]:
    """Select the CUDA GPU ordinal with the largest total memory (pure ctypes)."""
    lib_name = "nvcuda.dll" if sys.platform == "win32" else "libcuda.so.1"
    driver = ctypes.WinDLL(lib_name) if sys.platform == "win32" else ctypes.CDLL(lib_name)
    driver.cuInit.argtypes = [ctypes.c_uint]
    driver.cuDeviceGetCount.argtypes = [ctypes.POINTER(ctypes.c_int)]
    driver.cuDeviceGet.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_int]
    driver.cuDeviceGetName.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    driver.cuDeviceTotalMem_v2.argtypes = [ctypes.POINTER(ctypes.c_size_t), ctypes.c_int]

    if driver.cuInit(0) != 0:
        raise RuntimeError("CUDA cuInit failed.")
    count = ctypes.c_int()
    if driver.cuDeviceGetCount(ctypes.byref(count)) != 0 or count.value <= 0:
        raise RuntimeError("No NVIDIA CUDA GPU detected.")
    best_ord = 0
    best_name = "NVIDIA GPU"
    best_mem = -1
    for ordinal in range(count.value):
        dev = ctypes.c_int()
        if driver.cuDeviceGet(ctypes.byref(dev), ordinal) != 0:
            continue
        mem = ctypes.c_size_t()
        if driver.cuDeviceTotalMem_v2(ctypes.byref(mem), dev) != 0:
            continue
        if mem.value > best_mem:
            buf = ctypes.create_string_buffer(256)
            driver.cuDeviceGetName(buf, len(buf), dev)
            best_ord = ordinal
            best_name = buf.value.decode("utf-8", errors="replace")
            best_mem = mem.value
    return best_ord, best_name


def group_diarized_words(words: list[dict[str, Any]], fallback_text: str = "") -> list[dict[str, Any]]:
    """Split a word stream with Nemotron speaker tags into contiguous per-speaker turns."""
    if not words:
        clean = str(fallback_text or "").strip()
        return [{"diar_cluster": "D0", "text": clean, "words": [], "start_ms": 0, "end_ms": 0}] if clean else []

    turns: list[dict[str, Any]] = []
    cur_spk: int | None = None
    cur_words: list[dict[str, Any]] = []

    def _flush() -> None:
        if not cur_words:
            return
        spk_tag = cur_spk if (cur_spk is not None and cur_spk >= 0) else 0
        raw_tokens = [str(w.get("word") or "") for w in cur_words]
        joined = " ".join(t.strip() for t in raw_tokens if t.strip())
        # Tighten space before punctuation
        for p in (".", ",", "!", "?", ";", ":", "'s", "n't"):
            joined = joined.replace(f" {p}", p)
        turns.append(
            {
                "diar_cluster": f"D{spk_tag}",
                "text": joined.strip(),
                "words": list(cur_words),
                "start_ms": int(cur_words[0].get("start_ms") or 0),
                "end_ms": int(cur_words[-1].get("end_ms") or 0),
            }
        )

    for w in words:
        raw_spk = w.get("speaker")
        spk = int(raw_spk) if isinstance(raw_spk, int) and raw_spk >= 0 else (cur_spk if cur_spk is not None else 0)
        if cur_spk is not None and spk != cur_spk and cur_words:
            _flush()
            cur_words = []
        cur_spk = spk
        cur_words.append(w)
    _flush()

    if len(turns) == 1 and fallback_text.strip():
        turns[0]["text"] = fallback_text.strip()
    return [t for t in turns if t["text"]]


def _run_native_worker(argv: list[str]) -> int:
    """Subprocess entrypoint owning the persistent NeMo-Speech.cpp C ABI recognizer."""
    parser = argparse.ArgumentParser(description="Persistent NeMo-Speech.cpp Nemotron Streaming Worker")
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--diar-model", required=True, type=Path)
    parser.add_argument("--gpu", type=int, default=None)
    args = parser.parse_args(argv)

    def _pub(status: str, **fields: Any) -> None:
        print(json.dumps({"status": status, **fields}, ensure_ascii=False), flush=True)

    try:
        selected_gpu, gpu_name = largest_nvidia_gpu() if args.gpu is None else (args.gpu, f"cuda:{args.gpu}")
    except Exception:
        selected_gpu, gpu_name = -1, "CPU"

    class BackendConfig(ctypes.Structure):
        _fields_ = [("size", ctypes.c_size_t), ("gpu", ctypes.c_int32)]

    class ModelConfig(ctypes.Structure):
        _fields_ = [("size", ctypes.c_size_t), ("path", ctypes.c_char_p), ("name", ctypes.c_char_p)]

    class DiarizationConfig(ctypes.Structure):
        _fields_ = [
            ("size", ctypes.c_size_t),
            ("model_path", ctypes.c_char_p),
            ("chunk_frames", ctypes.c_int32),
            ("right_context_frames", ctypes.c_int32),
            ("left_context_frames", ctypes.c_int32),
            ("fifo_frames", ctypes.c_int32),
            ("spkcache_frames", ctypes.c_int32),
            ("update_period_frames", ctypes.c_int32),
        ]

    class RecognizerConfig(ctypes.Structure):
        _fields_ = [
            ("size", ctypes.c_size_t),
            ("backend", ctypes.POINTER(BackendConfig)),
            ("model", ctypes.POINTER(ModelConfig)),
            ("streaming", ctypes.c_void_p),
            ("decoder", ctypes.c_void_p),
            ("vad", ctypes.c_void_p),
            ("endpointing", ctypes.c_void_p),
            ("postproc", ctypes.c_void_p),
            ("diar", ctypes.POINTER(DiarizationConfig)),
            ("batching", ctypes.c_void_p),
        ]

    class RecognitionOptions(ctypes.Structure):
        _fields_ = [
            ("size", ctypes.c_size_t),
            ("request_id", ctypes.c_char_p),
            ("language_code", ctypes.c_char_p),
            ("interim_results", ctypes.c_bool),
            ("enable_word_time_offsets", ctypes.c_bool),
            ("enable_automatic_punctuation", ctypes.c_bool),
            ("verbatim_transcripts", ctypes.c_bool),
            ("profanity_filter", ctypes.c_bool),
            ("stop_history_eou_ms", ctypes.c_int32),
            ("speech_contexts", ctypes.c_void_p),
            ("speech_context_count", ctypes.c_size_t),
            ("max_alternatives", ctypes.c_int32),
            ("enable_speaker_diarization", ctypes.c_bool),
            ("max_speaker_count", ctypes.c_int32),
        ]

    bin_dir = args.runtime / "bin"
    if not bin_dir.is_dir():
        bin_dir = args.runtime
    dll_cookie = os.add_dll_directory(str(bin_dir)) if hasattr(os, "add_dll_directory") else None
    lib_name = (
        "nemo_speech_asr_c.dll"
        if sys.platform == "win32"
        else ("libnemo_speech_asr_c.dylib" if sys.platform == "darwin" else "libnemo_speech_asr_c.so")
    )
    lib = ctypes.CDLL(str(bin_dir / lib_name))

    lib.nemo_speech_asr_last_error.argtypes = []
    lib.nemo_speech_asr_last_error.restype = ctypes.c_char_p
    lib.nemo_speech_asr_version.argtypes = []
    lib.nemo_speech_asr_version.restype = ctypes.c_char_p
    lib.nemo_speech_asr_create.argtypes = [ctypes.POINTER(RecognizerConfig), ctypes.POINTER(ctypes.c_void_p)]
    lib.nemo_speech_asr_create.restype = ctypes.c_int
    lib.nemo_speech_asr_destroy.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_destroy.restype = None
    lib.nemo_speech_asr_recognition_options_default.argtypes = []
    lib.nemo_speech_asr_recognition_options_default.restype = RecognitionOptions
    lib.nemo_speech_asr_streaming_recognize.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(RecognitionOptions),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    lib.nemo_speech_asr_streaming_recognize.restype = ctypes.c_int
    lib.nemo_speech_asr_stream_push_f32.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_size_t,
        ctypes.c_int32,
    ]
    lib.nemo_speech_asr_stream_push_f32.restype = ctypes.c_int
    lib.nemo_speech_asr_stream_next.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    lib.nemo_speech_asr_stream_next.restype = ctypes.c_int
    lib.nemo_speech_asr_stream_finish.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_stream_finish.restype = ctypes.c_int
    lib.nemo_speech_asr_stream_force_endpoint.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_stream_force_endpoint.restype = ctypes.c_int
    lib.nemo_speech_asr_stream_close.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_stream_close.restype = None
    lib.nemo_speech_asr_result_destroy.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_result_destroy.restype = None
    lib.nemo_speech_asr_result_is_final.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_result_is_final.restype = ctypes.c_bool
    lib.nemo_speech_asr_result_audio_processed.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_result_audio_processed.restype = ctypes.c_float
    lib.nemo_speech_asr_result_alternative_count.argtypes = [ctypes.c_void_p]
    lib.nemo_speech_asr_result_alternative_count.restype = ctypes.c_size_t
    lib.nemo_speech_asr_result_transcript.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    lib.nemo_speech_asr_result_transcript.restype = ctypes.c_char_p
    lib.nemo_speech_asr_result_word_count.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    lib.nemo_speech_asr_result_word_count.restype = ctypes.c_size_t
    lib.nemo_speech_asr_result_word_text.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t]
    lib.nemo_speech_asr_result_word_text.restype = ctypes.c_char_p
    lib.nemo_speech_asr_result_word_start_time.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t]
    lib.nemo_speech_asr_result_word_start_time.restype = ctypes.c_int32
    lib.nemo_speech_asr_result_word_end_time.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t]
    lib.nemo_speech_asr_result_word_end_time.restype = ctypes.c_int32
    lib.nemo_speech_asr_result_word_speaker_tag.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t]
    lib.nemo_speech_asr_result_word_speaker_tag.restype = ctypes.c_int32

    t0 = time.perf_counter()
    backend = BackendConfig(ctypes.sizeof(BackendConfig), selected_gpu)
    model = ModelConfig(ctypes.sizeof(ModelConfig), str(args.model).encode("utf-8"), None)
    diar = DiarizationConfig()
    diar.size = ctypes.sizeof(DiarizationConfig)
    diar.model_path = str(args.diar_model).encode("utf-8")
    diar.left_context_frames = -1
    cfg = RecognizerConfig()
    cfg.size = ctypes.sizeof(RecognizerConfig)
    cfg.backend = ctypes.pointer(backend)
    cfg.model = ctypes.pointer(model)
    cfg.diar = ctypes.pointer(diar)

    recognizer = ctypes.c_void_p()
    rc = lib.nemo_speech_asr_create(ctypes.byref(cfg), ctypes.byref(recognizer))
    if rc != 0:
        err = (lib.nemo_speech_asr_last_error() or b"create failed").decode("utf-8", errors="replace")
        _pub("error", message=err)
        return 1

    stream = ctypes.c_void_p()

    def _require(code: int) -> None:
        if code != 0:
            err = (lib.nemo_speech_asr_last_error() or b"unknown error").decode("utf-8", errors="replace")
            raise RuntimeError(err)

    def _drain() -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        while True:
            res = ctypes.c_void_p()
            _require(lib.nemo_speech_asr_stream_next(stream, ctypes.byref(res)))
            if not res:
                return results
            try:
                text = ""
                words: list[dict[str, Any]] = []
                if lib.nemo_speech_asr_result_alternative_count(res):
                    text = (lib.nemo_speech_asr_result_transcript(res, 0) or b"").decode("utf-8", errors="replace")
                    for idx in range(lib.nemo_speech_asr_result_word_count(res, 0)):
                        words.append(
                            {
                                "word": (lib.nemo_speech_asr_result_word_text(res, 0, idx) or b"").decode(
                                    "utf-8", errors="replace"
                                ),
                                "start_ms": int(lib.nemo_speech_asr_result_word_start_time(res, 0, idx)),
                                "end_ms": int(lib.nemo_speech_asr_result_word_end_time(res, 0, idx)),
                                "speaker": int(lib.nemo_speech_asr_result_word_speaker_tag(res, 0, idx)),
                            }
                        )
                results.append(
                    {
                        "text": text,
                        "words": words,
                        "is_final": bool(lib.nemo_speech_asr_result_is_final(res)),
                        "audio_processed_seconds": float(lib.nemo_speech_asr_result_audio_processed(res)),
                    }
                )
            finally:
                lib.nemo_speech_asr_result_destroy(res)

    try:
        _pub(
            "ready",
            engine="Nemotron",
            version=(lib.nemo_speech_asr_version() or b"0.2.0").decode("utf-8", errors="replace"),
            device="cpu" if selected_gpu < 0 else f"cuda:{selected_gpu}",
            gpu_name=gpu_name,
            load_sec=round(time.perf_counter() - t0, 2),
        )
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                cmd = json.loads(line)
                action = str(cmd.get("cmd") or "").strip().lower()
                if action == "close":
                    break
                if action == "ping":
                    _pub("pong")
                elif action == "start_stream":
                    if stream:
                        lib.nemo_speech_asr_stream_close(stream)
                        stream = ctypes.c_void_p()
                    opts = lib.nemo_speech_asr_recognition_options_default()
                    opts.interim_results = True
                    opts.enable_word_time_offsets = True
                    opts.enable_automatic_punctuation = True
                    opts.enable_speaker_diarization = bool(cmd.get("enable_diarization", True))
                    if cmd.get("max_speaker_count"):
                        opts.max_speaker_count = int(cmd["max_speaker_count"])
                    _require(lib.nemo_speech_asr_streaming_recognize(recognizer, ctypes.byref(opts), ctypes.byref(stream)))
                    _pub("stream_started")
                elif action == "push_pcm":
                    if not stream:
                        raise RuntimeError("No active Nemotron stream.")
                    pcm = array.array("h", base64.b64decode(cmd["pcm"]))
                    if sys.byteorder != "little":
                        pcm.byteswap()
                    samples = array.array("f", (s / 32768.0 for s in pcm))
                    buf = (ctypes.c_float * len(samples)).from_buffer(samples)
                    _require(lib.nemo_speech_asr_stream_push_f32(stream, buf, len(samples), int(cmd.get("sample_rate", 16000))))
                    _pub("chunk_result", results=_drain())
                elif action == "finish_stream":
                    if not stream:
                        _pub("stream_finished", results=[])
                        continue
                    _require(lib.nemo_speech_asr_stream_finish(stream))
                    results = _drain()
                    lib.nemo_speech_asr_stream_close(stream)
                    stream = ctypes.c_void_p()
                    _pub("stream_finished", results=results)
                elif action == "force_endpoint":
                    if not stream:
                        _pub("endpoint_result", results=[])
                        continue
                    _require(lib.nemo_speech_asr_stream_force_endpoint(stream))
                    _pub("endpoint_result", results=_drain())
                elif action == "abort_stream":
                    if stream:
                        lib.nemo_speech_asr_stream_close(stream)
                        stream = ctypes.c_void_p()
                    _pub("stream_aborted")
                elif action == "transcribe_once":
                    if stream:
                        lib.nemo_speech_asr_stream_close(stream)
                        stream = ctypes.c_void_p()
                    opts = lib.nemo_speech_asr_recognition_options_default()
                    opts.interim_results = False
                    opts.enable_word_time_offsets = True
                    opts.enable_automatic_punctuation = True
                    opts.enable_speaker_diarization = bool(cmd.get("enable_diarization", True))
                    _require(lib.nemo_speech_asr_streaming_recognize(recognizer, ctypes.byref(opts), ctypes.byref(stream)))
                    pcm = array.array("h", base64.b64decode(cmd["pcm"]))
                    if sys.byteorder != "little":
                        pcm.byteswap()
                    samples = array.array("f", (s / 32768.0 for s in pcm))
                    sr = int(cmd.get("sample_rate", 16000))
                    # Push in 160 ms slices so streaming diarizer frames cleanly
                    step = max(1600, int(sr * 0.16))
                    all_results: list[dict[str, Any]] = []
                    for pos in range(0, len(samples), step):
                        sl = samples[pos : pos + step]
                        buf = (ctypes.c_float * len(sl)).from_buffer(sl)
                        _require(lib.nemo_speech_asr_stream_push_f32(stream, buf, len(sl), sr))
                        all_results.extend(_drain())
                    _require(lib.nemo_speech_asr_stream_finish(stream))
                    all_results.extend(_drain())
                    lib.nemo_speech_asr_stream_close(stream)
                    stream = ctypes.c_void_p()
                    _pub("once_result", results=all_results)
                else:
                    _pub("error", message=f"Unknown command: {action}")
            except Exception as exc:
                if stream:
                    lib.nemo_speech_asr_stream_close(stream)
                    stream = ctypes.c_void_p()
                traceback.print_exc(file=sys.stderr)
                _pub("error", message=str(exc))
    finally:
        if stream:
            lib.nemo_speech_asr_stream_close(stream)
        lib.nemo_speech_asr_destroy(recognizer)
        if dll_cookie is not None:
            dll_cookie.close()
    return 0


class PersistentNemotronEngine:
    """Thread-safe daemon owner of ONE warm NeMo-Speech.cpp Nemotron ASR + Diarization GPU worker."""

    def __init__(self, gpu: int | None = None) -> None:
        self._gpu = gpu
        self._lock = threading.RLock()
        self._proc: subprocess.Popen[str] | None = None
        self._info: dict[str, Any] = {"running": False, "ready": False}
        self._stream_open = False

    def status(self) -> dict[str, Any]:
        paths = discover_nemo_speech_paths()
        with self._lock:
            alive = bool(self._proc and self._proc.poll() is None)
            return {
                **paths,
                "worker_running": alive,
                "stream_open": self._stream_open and alive,
                "worker_info": dict(self._info) if alive else {},
            }

    def ensure_started(self, timeout: float = 30.0) -> dict[str, Any]:
        with self._lock:
            if self._proc and self._proc.poll() is None and self._info.get("ready"):
                return {"ok": True, **self._info}
            paths = discover_nemo_speech_paths()
            if not paths["ready"]:
                return {
                    "ok": False,
                    "status": "missing_dependencies",
                    "paths": paths,
                    "error": (
                        "NeMo-Speech.cpp C runtime or Nemotron ASR/Diarization GGUF models not found. "
                        "Install via `roshi-transcription-mcp` (`setup_dependencies`) or set ROSHI_NEMO_SPEECH_RUNTIME."
                    ),
                }
            cmd = [
                sys.executable,
                "-m",
                "live_chat_mcp.nemotron_engine",
                "worker",
                "--runtime",
                paths["runtime_dir"],
                "--model",
                paths["asr_model"],
                "--diar-model",
                paths["diar_model"],
            ]
            if self._gpu is not None:
                cmd.extend(["--gpu", str(self._gpu)])
            self._proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                bufsize=1,
            )
            line = self._proc.stdout.readline().strip() if self._proc.stdout else ""
            if not line:
                err = self._proc.stderr.read().strip()[-500:] if self._proc.stderr else "Nemotron worker exited early."
                self.close()
                return {"ok": False, "error": err}
            msg = json.loads(line)
            if msg.get("status") != "ready":
                self.close()
                return {"ok": False, "error": str(msg.get("message") or "Nemotron failed to initialize.")}
            self._info = {"running": True, "ready": True, **msg}
            return {"ok": True, **self._info}

    def _rpc(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if not self._proc or self._proc.poll() is not None or not self._proc.stdin or not self._proc.stdout:
                started = self.ensure_started()
                if not started.get("ok"):
                    return started
            assert self._proc and self._proc.stdin and self._proc.stdout
            self._proc.stdin.write(json.dumps(payload) + "\n")
            self._proc.stdin.flush()
            line = self._proc.stdout.readline().strip()
            if not line:
                self.close()
                return {"ok": False, "error": "Nemotron worker closed unexpectedly."}
            resp = json.loads(line)
            if resp.get("status") == "error":
                return {"ok": False, "error": str(resp.get("message") or "Nemotron error")}
            return {"ok": True, **resp}

    def start_stream(self, *, enable_diarization: bool = True, max_speaker_count: int = 4) -> dict[str, Any]:
        with self._lock:
            res = self._rpc(
                {
                    "cmd": "start_stream",
                    "enable_diarization": bool(enable_diarization),
                    "max_speaker_count": int(max_speaker_count),
                }
            )
            self._stream_open = bool(res.get("ok"))
            return res

    def push_pcm(self, pcm16: bytes, sample_rate: int = 16000) -> dict[str, Any]:
        return self._rpc(
            {
                "cmd": "push_pcm",
                "pcm": base64.b64encode(pcm16).decode("ascii"),
                "sample_rate": int(sample_rate),
            }
        )

    def finish_stream(self) -> dict[str, Any]:
        with self._lock:
            res = self._rpc({"cmd": "finish_stream"})
            self._stream_open = False
            return res

    def abort_stream(self) -> dict[str, Any]:
        with self._lock:
            if not self._proc or self._proc.poll() is not None:
                self._stream_open = False
                return {"ok": True}
            res = self._rpc({"cmd": "abort_stream"})
            self._stream_open = False
            return res

    def transcribe_pcm(
        self,
        pcm16: bytes,
        *,
        sample_rate: int = 16000,
        enable_diarization: bool = True,
    ) -> dict[str, Any]:
        """Transcribe & optionally diarize a complete 16 kHz PCM16 clip using the warm GPU worker."""
        with self._lock:
            res = self._rpc(
                {
                    "cmd": "transcribe_once",
                    "pcm": base64.b64encode(pcm16).decode("ascii"),
                    "sample_rate": int(sample_rate),
                    "enable_diarization": bool(enable_diarization),
                }
            )
            if not res.get("ok"):
                return res
            results = res.get("results") or []
            final_text = ""
            final_words: list[dict[str, Any]] = []
            for r in results:
                if r.get("text"):
                    final_text = str(r["text"])
                if r.get("words"):
                    final_words = list(r["words"])
            turns = group_diarized_words(final_words, fallback_text=final_text)
            return {
                "ok": True,
                "text": final_text.strip(),
                "words": final_words,
                "turns": turns,
            }

    def close(self) -> None:
        with self._lock:
            proc = self._proc
            self._proc = None
            self._stream_open = False
            self._info = {"running": False, "ready": False}
        if proc:
            try:
                if proc.stdin:
                    proc.stdin.write(json.dumps({"cmd": "close"}) + "\n")
                    proc.stdin.flush()
                proc.wait(timeout=2.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        raise SystemExit(_run_native_worker(sys.argv[2:]))
    print(json.dumps(discover_nemo_speech_paths(), indent=2))
