"""Cross-platform local audio capture, Windows Hardware AEC, multi-mic per-person capture, and interruptible playback.

Zero mandatory third-party audio binaries on Windows:
  - `list_audio_devices()`: enumerates all input microphones & output speakers via WinMM (`waveInGetDevCapsW`),
    or `sounddevice` on macOS/Linux.
  - `WindowsEchoCapture`: Windows Voice Capture DSP `SINGLE_CHANNEL_AEC` source mode + silent WASAPI
    reference render stream on the same audio endpoint, enabling continuous full-duplex capture while AI speaks.
  - `WinMMMicCapture`: pure-stdlib WinMM `waveIn` capture for any specific physical microphone device ID
    (16 kHz mono PCM16) so multiple people can each be mic'd up to one central computer simultaneously!
  - `InterruptibleAudioPlayer`: low-latency PCM/WAV playback pinned to the AEC render wave ID with
    exact `speech_id` instant stop (< 20 ms barge-in cancellation).
"""

from __future__ import annotations

import array
import ctypes
import io
import math
import struct
import subprocess
import sys
import threading
import time
import uuid
import wave
from collections import deque
from pathlib import Path
from typing import Any, Callable

if sys.platform == "win32":
    from ctypes import wintypes
else:
    wintypes = None  # type: ignore[assignment]


def pcm16_rms_db(pcm_bytes: bytes) -> float:
    """Compute RMS energy in dBFS for 16-bit little-endian mono PCM."""
    if not pcm_bytes or len(pcm_bytes) < 2:
        return -96.0
    samples = array.array("h")
    usable = len(pcm_bytes) - (len(pcm_bytes) % 2)
    samples.frombytes(pcm_bytes[:usable])
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples:
        return -96.0
    sq = sum(s * s for s in samples)
    rms = math.sqrt(sq / len(samples)) / 32768.0
    if rms <= 1e-6:
        return -96.0
    return round(20.0 * math.log10(rms), 1)


def write_pcm16_wav(path: Path, pcm_bytes: bytes, sample_rate: int = 16000, channels: int = 1) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return path


def read_wav_pcm(path: Path) -> tuple[bytes, int, int, int]:
    """Return (pcm_bytes, sample_rate, channels, sampwidth) from a WAV file."""
    with wave.open(str(path), "rb") as wf:
        return wf.readframes(wf.getnframes()), wf.getframerate(), wf.getnchannels(), wf.getsampwidth()


def wav_bytes_to_pcm16_16k_mono(raw_wav: bytes) -> bytes:
    """Decode WAV bytes and cleanly resample/downmix to 16 kHz mono PCM16 (pure stdlib)."""
    with wave.open(io.BytesIO(raw_wav), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        frames = wf.readframes(wf.getnframes())
    if sw != 2:
        raise ValueError(f"Expected 16-bit PCM WAV (got {sw * 8}-bit).")
    samples = array.array("h")
    samples.frombytes(frames)
    if sys.byteorder != "little":
        samples.byteswap()
    if ch > 1:
        mono = array.array("h", (int(sum(samples[i : i + ch]) / ch) for i in range(0, len(samples) - ch + 1, ch)))
    else:
        mono = samples
    if sr == 16000 or not mono:
        if sys.byteorder != "little":
            mono.byteswap()
        return mono.tobytes()
    # Linear interpolation resampler to 16 kHz
    ratio = sr / 16000.0
    out_len = max(1, int(round(len(mono) / ratio)))
    out = array.array("h", [0] * out_len)
    n = len(mono)
    for i in range(out_len):
        pos = i * ratio
        idx = int(pos)
        frac = pos - idx
        s0 = mono[idx] if idx < n else mono[-1]
        s1 = mono[idx + 1] if idx + 1 < n else s0
        val = int(round(s0 + (s1 - s0) * frac))
        out[i] = max(-32768, min(32767, val))
    if sys.byteorder != "little":
        out.byteswap()
    return out.tobytes()


# ── Audio Device Enumeration ────────────────────────────────────────────────


def list_audio_devices() -> dict[str, Any]:
    """Enumerate all available local microphones (input) and speakers (output)."""
    inputs: list[dict[str, Any]] = []
    outputs: list[dict[str, Any]] = []

    if sys.platform == "win32":
        class WAVEINCAPSW(ctypes.Structure):
            _pack_ = 1
            _fields_ = [
                ("wMid", wintypes.WORD),
                ("wPid", wintypes.WORD),
                ("vDriverVersion", wintypes.UINT),
                ("szPname", wintypes.WCHAR * 32),
                ("dwFormats", wintypes.DWORD),
                ("wChannels", wintypes.WORD),
                ("wReserved1", wintypes.WORD),
            ]

        class WAVEOUTCAPSW(ctypes.Structure):
            _pack_ = 1
            _fields_ = [
                ("wMid", wintypes.WORD),
                ("wPid", wintypes.WORD),
                ("vDriverVersion", wintypes.UINT),
                ("szPname", wintypes.WCHAR * 32),
                ("dwFormats", wintypes.DWORD),
                ("wChannels", wintypes.WORD),
                ("wReserved1", wintypes.WORD),
                ("dwSupport", wintypes.DWORD),
            ]

        try:
            winmm = ctypes.WinDLL("winmm", use_last_error=True)
            in_count = int(winmm.waveInGetNumDevs())
            for idx in range(in_count):
                caps = WAVEINCAPSW()
                if winmm.waveInGetDevCapsW(idx, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
                    inputs.append(
                        {
                            "device_id": str(idx),
                            "index": idx,
                            "name": str(caps.szPname).strip(),
                            "channels": int(caps.wChannels or 1),
                            "backend": "winmm",
                            "is_default": idx == 0,
                        }
                    )
            out_count = int(winmm.waveOutGetNumDevs())
            for idx in range(out_count):
                caps = WAVEOUTCAPSW()
                if winmm.waveOutGetDevCapsW(idx, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
                    outputs.append(
                        {
                            "device_id": str(idx),
                            "index": idx,
                            "name": str(caps.szPname).strip(),
                            "channels": int(caps.wChannels or 2),
                            "backend": "winmm",
                            "is_default": idx == 0,
                        }
                    )
        except Exception as exc:
            return {"inputs": inputs, "outputs": outputs, "aec_supported": True, "error": str(exc)}
        return {"inputs": inputs, "outputs": outputs, "aec_supported": True}

    try:
        import sounddevice as sd  # type: ignore[import-not-found]

        default_in, default_out = sd.default.device
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0:
                inputs.append(
                    {
                        "device_id": str(idx),
                        "index": idx,
                        "name": str(dev.get("name", f"Input {idx}")),
                        "channels": int(dev.get("max_input_channels", 1)),
                        "backend": "sounddevice",
                        "is_default": idx == default_in,
                    }
                )
            if dev.get("max_output_channels", 0) > 0:
                outputs.append(
                    {
                        "device_id": str(idx),
                        "index": idx,
                        "name": str(dev.get("name", f"Output {idx}")),
                        "channels": int(dev.get("max_output_channels", 2)),
                        "backend": "sounddevice",
                        "is_default": idx == default_out,
                    }
                )
    except Exception:
        pass
    return {"inputs": inputs, "outputs": outputs, "aec_supported": False}


# ── Windows Voice Capture DSP Hardware AEC (SINGLE_CHANNEL_AEC) ─────────────

if sys.platform == "win32":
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

    class _PropertyKey(ctypes.Structure):
        _fields_ = [("format", _GUID), ("property", _DWORD)]

    class _VariantValue(ctypes.Union):
        _fields_ = [
            ("integer", ctypes.c_long),
            ("boolean", ctypes.c_short),
            ("native_storage", ctypes.c_longlong * 2),
        ]

    class _PropVariant(ctypes.Structure):
        _anonymous_ = ("value",)
        _fields_ = [
            ("type", wintypes.WORD),
            ("reserved1", wintypes.WORD),
            ("reserved2", wintypes.WORD),
            ("reserved3", wintypes.WORD),
            ("value", _VariantValue),
        ]

    class _WaveFormatEx(ctypes.Structure):
        _pack_ = 1
        _fields_ = [
            ("format", wintypes.WORD),
            ("channels", wintypes.WORD),
            ("sample_rate", _DWORD),
            ("average_rate", _DWORD),
            ("alignment", wintypes.WORD),
            ("sample_bits", wintypes.WORD),
            ("extension", wintypes.WORD),
        ]

    class _WaveHdr(ctypes.Structure):
        _fields_ = [
            ("lpData", ctypes.c_void_p),
            ("dwBufferLength", _DWORD),
            ("dwBytesRecorded", _DWORD),
            ("dwUser", ctypes.c_size_t),
            ("dwFlags", _DWORD),
            ("dwLoops", _DWORD),
            ("lpNext", ctypes.c_void_p),
            ("reserved", ctypes.c_size_t),
        ]

    class _MediaType(ctypes.Structure):
        _fields_ = [
            ("major", _GUID),
            ("subtype", _GUID),
            ("fixed_samples", wintypes.BOOL),
            ("temporal_compression", wintypes.BOOL),
            ("sample_size", _DWORD),
            ("format_type", _GUID),
            ("unknown", _VOID),
            ("format_length", _DWORD),
            ("format", _VOID),
        ]

    class _OutputBuffer(ctypes.Structure):
        _fields_ = [
            ("buffer", _VOID),
            ("status", _DWORD),
            ("timestamp", ctypes.c_longlong),
            ("duration", ctypes.c_longlong),
        ]

    def _com_method(pointer: Any, slot: int, result: Any, *arguments: Any) -> Any:
        table = ctypes.cast(pointer, _POINTER(_POINTER(_VOID))).contents
        return ctypes.WINFUNCTYPE(result, _VOID, *arguments)(table[slot])

    def _com_check(result: int, operation: str) -> int:
        if result < 0:
            raise OSError(f"{operation}: HRESULT 0x{result & 0xFFFFFFFF:08X}")
        return result

    def _com_release(pointer: Any) -> None:
        if pointer:
            _com_method(pointer, 2, wintypes.ULONG)(pointer)

    class _MediaBuffer:
        def __init__(self) -> None:
            self.storage = (ctypes.c_ubyte * 32000)()
            self.length = 0
            self.references = 1
            self.iunknown = bytes(_GUID.parse("00000000-0000-0000-c000-000000000046"))
            self.ibuffer = bytes(_GUID.parse("59eff8b9-938c-4a26-82f2-95cb84cdc837"))
            self.callbacks = [
                ctypes.WINFUNCTYPE(_HRESULT, _VOID, _POINTER(_GUID), _POINTER(_VOID))(self.query),
                ctypes.WINFUNCTYPE(wintypes.ULONG, _VOID)(self.add_ref),
                ctypes.WINFUNCTYPE(wintypes.ULONG, _VOID)(self.release),
                ctypes.WINFUNCTYPE(_HRESULT, _VOID, _DWORD)(self.set_length),
                ctypes.WINFUNCTYPE(_HRESULT, _VOID, _POINTER(_DWORD))(self.get_max_length),
                ctypes.WINFUNCTYPE(_HRESULT, _VOID, _POINTER(_VOID), _POINTER(_DWORD))(self.get_buffer_and_length),
            ]
            self.table = (_VOID * len(self.callbacks))(*(ctypes.cast(cb, _VOID).value for cb in self.callbacks))
            self.instance = _VOID(ctypes.addressof(self.table))
            self.pointer = ctypes.cast(ctypes.pointer(self.instance), _VOID)

        def query(self, unused: Any, interface: Any, output: Any) -> int:
            if not output:
                return -2147467261
            output[0] = None
            if interface and bytes(interface.contents) in (self.iunknown, self.ibuffer):
                output[0] = self.pointer.value
                self.references += 1
                return 0
            return -2147467262

        def add_ref(self, unused: Any) -> int:
            self.references += 1
            return self.references

        def release(self, unused: Any) -> int:
            self.references -= 1
            return self.references

        def set_length(self, unused: Any, length: int) -> int:
            if length > ctypes.sizeof(self.storage):
                return -2147024809
            self.length = length
            return 0

        def get_max_length(self, unused: Any, output: Any) -> int:
            if not output:
                return -2147467261
            output[0] = ctypes.sizeof(self.storage)
            return 0

        def get_buffer_and_length(self, unused: Any, data: Any, length: Any) -> int:
            if data:
                data[0] = ctypes.addressof(self.storage)
            if length:
                length[0] = self.length
            return 0


class WindowsEchoCapture:
    """Hardware-grade Windows Voice Capture DSP SINGLE_CHANNEL_AEC source capture (16 kHz mono PCM16)."""

    def __init__(self, on_event: Callable[[str, dict[str, Any]], None] | None = None) -> None:
        self._on_event = on_event
        self.render_wave_id: int | None = None
        self.render_endpoint_id: str | None = None
        self.capture_endpoint_id: str | None = None
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._condition = threading.Condition()
        self._frames: deque[bytes] = deque()
        self._done = False
        self._error: Exception | None = None
        self._thread: threading.Thread | None = None

    def _emit(self, name: str, **fields: Any) -> None:
        if self._on_event:
            try:
                self._on_event(name, fields)
            except Exception:
                pass

    def start(self) -> None:
        if sys.platform != "win32":
            raise RuntimeError("WindowsEchoCapture requires Windows.")
        with self._condition:
            if self._thread is None:
                self._thread = threading.Thread(target=self._capture_worker, name="roshi-aec-capture", daemon=True)
                self._thread.start()
        self._ready.wait(timeout=8.0)
        with self._condition:
            if self._error:
                raise self._error
            if self._done:
                raise RuntimeError("AEC capture stopped during initialization.")

    def read_frame(self, timeout: float = 0.2) -> bytes | None:
        deadline = time.monotonic() + timeout
        with self._condition:
            while not self._frames and not self._done:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return None
                self._condition.wait(remaining)
            if self._frames:
                return self._frames.popleft()
            if self._error:
                raise self._error
            return None

    def close(self) -> None:
        self._stop.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        else:
            with self._condition:
                self._done = True
                self._condition.notify_all()

    def _capture_worker(self) -> None:
        ole = None
        initialized = False
        enumerator = _VOID()
        render_device = _VOID()
        audio_client = _VOID()
        render_client = _VOID()
        dmo = _VOID()
        properties = _VOID()
        mix_format = _VOID()
        streaming = False
        render_started = False
        failures: list[str] = []
        output = None

        def create(class_id: str, interface_id: str, target: Any) -> None:
            _com_check(
                ole.CoCreateInstance(
                    ctypes.byref(_GUID.parse(class_id)),
                    None,
                    1,
                    ctypes.byref(_GUID.parse(interface_id)),
                    ctypes.byref(target),
                ),
                "CoCreateInstance",
            )

        def endpoint_id(device: Any) -> str:
            res = _VOID()
            _com_check(_com_method(device, 5, _HRESULT, _POINTER(_VOID))(device, ctypes.byref(res)), "IMMDevice.GetId")
            try:
                return ctypes.wstring_at(res)
            finally:
                ole.CoTaskMemFree(res)

        def mapper_endpoint(direction: str) -> tuple[int, str]:
            winmm = ctypes.WinDLL("winmm", use_last_error=True)
            message = getattr(winmm, "wave" + direction + "Message")
            message.argtypes = [_VOID, wintypes.UINT, ctypes.c_size_t, ctypes.c_size_t]
            message.restype = wintypes.UINT
            preferred = _DWORD()
            flags = _DWORD()
            result = message(_VOID(0xFFFFFFFF), 0x2015, ctypes.addressof(preferred), ctypes.addressof(flags))
            if result or preferred.value == 0xFFFFFFFF:
                raise OSError(f"wave{direction}Message preferred device: MMRESULT {result}")
            extent = ctypes.c_size_t()
            result = message(_VOID(preferred.value), 0x0812, ctypes.addressof(extent), 0)
            if result:
                raise OSError(f"wave{direction}Message endpoint extent: MMRESULT {result}")
            text = ctypes.create_unicode_buffer(extent.value // ctypes.sizeof(ctypes.c_wchar))
            result = message(_VOID(preferred.value), 0x0811, ctypes.addressof(text), extent.value)
            if result:
                raise OSError(f"wave{direction}Message endpoint ID: MMRESULT {result}")
            return int(preferred.value), text.value

        def endpoint_index(flow: int, selected: str) -> int:
            collection = _VOID()
            _com_check(
                _com_method(enumerator, 3, _HRESULT, ctypes.c_int, _DWORD, _POINTER(_VOID))(
                    enumerator, flow, 1, ctypes.byref(collection)
                ),
                "EnumAudioEndpoints",
            )
            try:
                count = wintypes.UINT()
                _com_check(
                    _com_method(collection, 3, _HRESULT, _POINTER(wintypes.UINT))(collection, ctypes.byref(count)),
                    "GetCount",
                )
                for index in range(count.value):
                    device = _VOID()
                    _com_check(
                        _com_method(collection, 4, _HRESULT, wintypes.UINT, _POINTER(_VOID))(
                            collection, index, ctypes.byref(device)
                        ),
                        "Item",
                    )
                    try:
                        if endpoint_id(device).casefold() == selected.casefold():
                            return index
                    finally:
                        _com_release(device)
                raise RuntimeError(f"Preferred audio endpoint is not active: {selected}")
            finally:
                _com_release(collection)

        def set_property(property_id: int, value: int, variant_type: int = 3) -> None:
            key = _PropertyKey(_GUID.parse("6f52c567-0360-4bd2-9617-ccbf1421c939"), property_id)
            variant = _PropVariant()
            variant.type = variant_type
            if variant_type == 11:
                variant.boolean = value
            else:
                variant.integer = value
            _com_check(
                _com_method(properties, 6, _HRESULT, _POINTER(_PropertyKey), _POINTER(_PropVariant))(
                    properties, ctypes.byref(key), ctypes.byref(variant)
                ),
                f"IPropertyStore.SetValue({property_id})",
            )

        def fill_silence() -> None:
            padding = wintypes.UINT()
            _com_check(
                _com_method(audio_client, 6, _HRESULT, _POINTER(wintypes.UINT))(audio_client, ctypes.byref(padding)),
                "GetCurrentPadding",
            )
            available = render_frames.value - padding.value
            if available:
                data = _VOID()
                _com_check(
                    _com_method(render_client, 3, _HRESULT, wintypes.UINT, _POINTER(_VOID))(
                        render_client, available, ctypes.byref(data)
                    ),
                    "GetBuffer",
                )
                _com_check(
                    _com_method(render_client, 4, _HRESULT, wintypes.UINT, _DWORD)(render_client, available, 2),
                    "ReleaseBuffer",
                )

        def drain_output() -> None:
            while True:
                output.length = 0
                packet = _OutputBuffer(output.pointer, 0, 0, 0)
                status = _DWORD()
                _com_check(
                    _com_method(dmo, 22, _HRESULT, _DWORD, _DWORD, _POINTER(_OutputBuffer), _POINTER(_DWORD))(
                        dmo, 0, 1, ctypes.byref(packet), ctypes.byref(status)
                    ),
                    "ProcessOutput",
                )
                if output.length:
                    frame = ctypes.string_at(output.storage, output.length)
                    with self._condition:
                        self._frames.append(frame)
                        self._condition.notify_all()
                if not (packet.status & 0x01000000):
                    return

        try:
            ole = ctypes.WinDLL("ole32", use_last_error=True)
            ole.CoInitializeEx.argtypes = [_VOID, _DWORD]
            ole.CoInitializeEx.restype = _HRESULT
            ole.CoUninitialize.argtypes = []
            ole.CoUninitialize.restype = None
            ole.CoCreateInstance.argtypes = [_POINTER(_GUID), _VOID, _DWORD, _POINTER(_GUID), _POINTER(_VOID)]
            ole.CoCreateInstance.restype = _HRESULT
            ole.CoTaskMemFree.argtypes = [_VOID]
            ole.CoTaskMemFree.restype = None
            _com_check(ole.CoInitializeEx(None, 0), "CoInitializeEx")
            initialized = True
            create("bcde0395-e52f-467c-8e3d-c4579291692e", "a95664d2-9614-4f35-a746-de8db63617e6", enumerator)
            self.render_wave_id, self.render_endpoint_id = mapper_endpoint("Out")
            _, self.capture_endpoint_id = mapper_endpoint("In")
            render_index = endpoint_index(0, self.render_endpoint_id)
            capture_index = endpoint_index(1, self.capture_endpoint_id)
            _com_check(
                _com_method(enumerator, 5, _HRESULT, wintypes.LPCWSTR, _POINTER(_VOID))(
                    enumerator, self.render_endpoint_id, ctypes.byref(render_device)
                ),
                "GetDevice",
            )
            audio_iid = _GUID.parse("1cb9ad4c-dbfa-4c32-b178-c2f568a703b2")
            _com_check(
                _com_method(render_device, 3, _HRESULT, _POINTER(_GUID), _DWORD, _VOID, _POINTER(_VOID))(
                    render_device, ctypes.byref(audio_iid), 1, None, ctypes.byref(audio_client)
                ),
                "Activate(IAudioClient)",
            )
            _com_check(
                _com_method(audio_client, 8, _HRESULT, _POINTER(_VOID))(audio_client, ctypes.byref(mix_format)),
                "GetMixFormat",
            )
            _com_check(
                _com_method(
                    audio_client, 3, _HRESULT, ctypes.c_int, _DWORD, ctypes.c_longlong, ctypes.c_longlong, _VOID, _POINTER(_GUID)
                )(audio_client, 0, 0, 1000000, 0, mix_format, None),
                "IAudioClient.Initialize",
            )
            render_frames = wintypes.UINT()
            _com_check(
                _com_method(audio_client, 4, _HRESULT, _POINTER(wintypes.UINT))(audio_client, ctypes.byref(render_frames)),
                "GetBufferSize",
            )
            render_iid = _GUID.parse("f294acfc-3146-4483-a7bf-addca7c260e2")
            _com_check(
                _com_method(audio_client, 14, _HRESULT, _POINTER(_GUID), _POINTER(_VOID))(
                    audio_client, ctypes.byref(render_iid), ctypes.byref(render_client)
                ),
                "GetService(IAudioRenderClient)",
            )
            fill_silence()
            _com_check(_com_method(audio_client, 10, _HRESULT)(audio_client), "IAudioClient.Start")
            render_started = True
            create("745057c7-f353-4f2d-a7ee-58434477730e", "d8ad0f58-5494-4102-97c5-ec798e59bcf4", dmo)
            property_iid = _GUID.parse("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99")
            _com_check(
                _com_method(dmo, 0, _HRESULT, _POINTER(_GUID), _POINTER(_VOID))(
                    dmo, ctypes.byref(property_iid), ctypes.byref(properties)
                ),
                "QueryInterface(IPropertyStore)",
            )
            set_property(2, 0)  # SINGLE_CHANNEL_AEC
            set_property(3, -1, 11)  # Source mode
            set_property(4, (render_index << 16) | capture_index)
            wf = _WaveFormatEx(1, 1, 16000, 32000, 2, 16, 0)
            mt = _MediaType(
                _GUID.parse("73647561-0000-0010-8000-00aa00389b71"),
                _GUID.parse("00000001-0000-0010-8000-00aa00389b71"),
                1,
                0,
                0,
                _GUID.parse("05589f81-c356-11ce-bf01-00aa0055595a"),
                None,
                ctypes.sizeof(wf),
                ctypes.addressof(wf),
            )
            _com_check(
                _com_method(dmo, 9, _HRESULT, _DWORD, _POINTER(_MediaType), _DWORD)(dmo, 0, ctypes.byref(mt), 0),
                "SetOutputType",
            )
            _com_check(_com_method(dmo, 18, _HRESULT)(dmo), "AllocateStreamingResources")
            streaming = True
            output = _MediaBuffer()
            self._emit("aec_opened", render_wave_id=self.render_wave_id, sample_rate=16000)
            self._ready.set()
            while not self._stop.is_set():
                fill_silence()
                drain_output()
                self._stop.wait(0.01)
        except BaseException as exc:
            failures.append(str(exc))
        finally:
            if streaming:
                try:
                    drain_output()
                except BaseException:
                    pass
                try:
                    _com_method(dmo, 19, _HRESULT)(dmo)
                except BaseException:
                    pass
            for ptr in (properties, dmo):
                try:
                    _com_release(ptr)
                except BaseException:
                    pass
            if render_started:
                try:
                    _com_method(audio_client, 11, _HRESULT)(audio_client)
                except BaseException:
                    pass
            for ptr in (render_client, audio_client, render_device, enumerator):
                try:
                    _com_release(ptr)
                except BaseException:
                    pass
            if mix_format and ole:
                try:
                    ole.CoTaskMemFree(mix_format)
                except BaseException:
                    pass
            if initialized and ole:
                try:
                    ole.CoUninitialize()
                except BaseException:
                    pass
            with self._condition:
                if failures:
                    self._error = RuntimeError("; ".join(failures))
                self._done = True
                self._condition.notify_all()
            self._ready.set()
            self._emit("aec_closed", errors=failures)


# ── Multi-Mic Per-Person WinMM Capture (Specific Physical Device ID) ────────


class WinMMMicCapture:
    """Capture 16 kHz mono PCM16 from a specific physical microphone device ID (supports N concurrent mics)."""

    def __init__(self, device_id: int | str = -1, chunk_ms: int = 80) -> None:
        self.device_id = 0xFFFFFFFF if str(device_id) in ("", "-1", "default") else int(device_id)
        self.chunk_ms = max(20, min(250, int(chunk_ms)))
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._cond = threading.Condition()
        self._frames: deque[bytes] = deque()
        self._done = False
        self._error: Exception | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if sys.platform != "win32":
            self._thread = threading.Thread(target=self._run_sounddevice, name=f"mic-{self.device_id}", daemon=True)
        else:
            self._thread = threading.Thread(target=self._run_winmm, name=f"winmm-mic-{self.device_id}", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=4.0)
        with self._cond:
            if self._error:
                raise self._error

    def read_frame(self, timeout: float = 0.2) -> bytes | None:
        deadline = time.monotonic() + timeout
        with self._cond:
            while not self._frames and not self._done:
                rem = deadline - time.monotonic()
                if rem <= 0:
                    return None
                self._cond.wait(rem)
            if self._frames:
                return self._frames.popleft()
            if self._error:
                raise self._error
            return None

    def close(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.5)
        with self._cond:
            self._done = True
            self._cond.notify_all()

    def _run_winmm(self) -> None:
        winmm = ctypes.WinDLL("winmm", use_last_error=True)
        hwi = wintypes.HANDLE()
        wf = _WaveFormatEx(1, 1, 16000, 32000, 2, 16, 0)
        chunk_bytes = int(16000 * 2 * (self.chunk_ms / 1000.0))
        chunk_bytes -= chunk_bytes % 2
        buf_count = 6
        buffers: list[Any] = []
        headers: list[_WaveHdr] = []
        opened = False
        try:
            res = winmm.waveInOpen(ctypes.byref(hwi), wintypes.UINT(self.device_id), ctypes.byref(wf), 0, 0, 0)
            if res != 0:
                raise OSError(f"waveInOpen(device={self.device_id}) failed: MMRESULT {res}")
            opened = True
            for _ in range(buf_count):
                buf = (ctypes.c_char * chunk_bytes)()
                hdr = _WaveHdr()
                hdr.lpData = ctypes.cast(buf, ctypes.c_void_p)
                hdr.dwBufferLength = chunk_bytes
                if winmm.waveInPrepareHeader(hwi, ctypes.byref(hdr), ctypes.sizeof(hdr)) != 0:
                    raise OSError("waveInPrepareHeader failed")
                if winmm.waveInAddBuffer(hwi, ctypes.byref(hdr), ctypes.sizeof(hdr)) != 0:
                    raise OSError("waveInAddBuffer failed")
                buffers.append(buf)
                headers.append(hdr)
            if winmm.waveInStart(hwi) != 0:
                raise OSError("waveInStart failed")
            self._ready.set()
            WHDR_DONE = 0x00000001
            while not self._stop.is_set():
                got_any = False
                for idx, hdr in enumerate(headers):
                    if hdr.dwFlags & WHDR_DONE:
                        nbytes = int(hdr.dwBytesRecorded)
                        if nbytes > 0:
                            chunk = ctypes.string_at(buffers[idx], nbytes)
                            with self._cond:
                                self._frames.append(chunk)
                                self._cond.notify_all()
                            got_any = True
                        hdr.dwBytesRecorded = 0
                        hdr.dwFlags &= ~WHDR_DONE
                        winmm.waveInAddBuffer(hwi, ctypes.byref(hdr), ctypes.sizeof(hdr))
                if not got_any:
                    self._stop.wait(0.015)
        except BaseException as exc:
            with self._cond:
                self._error = exc if isinstance(exc, Exception) else RuntimeError(str(exc))
        finally:
            if opened:
                try:
                    winmm.waveInReset(hwi)
                except Exception:
                    pass
                for hdr in headers:
                    try:
                        winmm.waveInUnprepareHeader(hwi, ctypes.byref(hdr), ctypes.sizeof(hdr))
                    except Exception:
                        pass
                try:
                    winmm.waveInClose(hwi)
                except Exception:
                    pass
            with self._cond:
                self._done = True
                self._cond.notify_all()
            self._ready.set()

    def _run_sounddevice(self) -> None:
        try:
            import sounddevice as sd  # type: ignore[import-not-found]

            dev = None if self.device_id == 0xFFFFFFFF else self.device_id
            blocksize = int(16000 * (self.chunk_ms / 1000.0))

            def cb(indata: Any, frames: int, time_info: Any, status: Any) -> None:
                if self._stop.is_set():
                    return
                with self._cond:
                    self._frames.append(bytes(indata))
                    self._cond.notify_all()

            with sd.RawInputStream(samplerate=16000, channels=1, dtype="int16", blocksize=blocksize, device=dev, callback=cb):
                self._ready.set()
                while not self._stop.is_set():
                    self._stop.wait(0.05)
        except BaseException as exc:
            with self._cond:
                self._error = exc if isinstance(exc, Exception) else RuntimeError(str(exc))
        finally:
            with self._cond:
                self._done = True
                self._cond.notify_all()
            self._ready.set()


# ── Interruptible Local Speaker Playback (Exact speech_id Barge-In) ─────────


class InterruptibleAudioPlayer:
    """Play synthesized WAV files locally with instant `<20ms` barge-in stop by `speech_id`."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active_speech_id: str = ""
        self._cancel_event: threading.Event | None = None
        self._active_hwo: Any = None
        self._active_proc: subprocess.Popen[Any] | None = None

    @property
    def active_speech_id(self) -> str:
        with self._lock:
            return self._active_speech_id

    @property
    def is_playing(self) -> bool:
        with self._lock:
            return bool(self._active_speech_id)

    def stop(self, speech_id: str = "") -> dict[str, Any]:
        """Stop active playback immediately (if `speech_id` given, only stop if it matches)."""
        with self._lock:
            if not self._active_speech_id:
                return {"stopped": False, "reason": "nothing_playing"}
            if speech_id and self._active_speech_id != speech_id:
                return {"stopped": False, "reason": "speech_id_mismatch", "active_speech_id": self._active_speech_id}
            stopped_id = self._active_speech_id
            if self._cancel_event:
                self._cancel_event.set()
            hwo = self._active_hwo
            proc = self._active_proc
        if sys.platform == "win32" and hwo:
            try:
                ctypes.WinDLL("winmm").waveOutReset(hwo)
            except Exception:
                pass
        if proc:
            try:
                proc.terminate()
            except Exception:
                pass
        return {"stopped": True, "speech_id": stopped_id}

    def play_wav(
        self,
        wav_path: Path,
        *,
        speech_id: str,
        render_wave_id: int | None = None,
        gain: float = 1.0,
    ) -> dict[str, Any]:
        """Play a WAV file synchronously until finished or interrupted via `stop()`."""
        cancel = threading.Event()
        with self._lock:
            if self._cancel_event:
                self._cancel_event.set()
            self._active_speech_id = speech_id
            self._cancel_event = cancel
            self._active_hwo = None
            self._active_proc = None

        interrupted = False
        t0 = time.monotonic()
        try:
            if sys.platform == "win32":
                interrupted = self._play_winmm(Path(wav_path), cancel, render_wave_id, gain=gain)
            else:
                interrupted = self._play_posix(Path(wav_path), cancel)
        finally:
            with self._lock:
                if self._active_speech_id == speech_id:
                    self._active_speech_id = ""
                    self._cancel_event = None
                    self._active_hwo = None
                    self._active_proc = None
        return {
            "ok": True,
            "speech_id": speech_id,
            "interrupted": interrupted,
            "duration_sec": round(time.monotonic() - t0, 2),
        }

    def _play_winmm(self, wav_path: Path, cancel: threading.Event, render_wave_id: int | None, gain: float = 1.0) -> bool:
        pcm, sr, ch, sw = read_wav_pcm(wav_path)
        if not pcm:
            return False
        g = max(0.15, min(2.0, float(gain or 1.0)))
        if sw == 2 and abs(g - 1.0) > 0.02:
            samples = array.array("h")
            samples.frombytes(pcm)
            if sys.byteorder != "little":
                samples.byteswap()
            scaled = array.array("h", (max(-32768, min(32767, int(round(s * g)))) for s in samples))
            if sys.byteorder != "little":
                scaled.byteswap()
            pcm = scaled.tobytes()
        winmm = ctypes.WinDLL("winmm", use_last_error=True)
        hwo = wintypes.HANDLE()
        dev_id = 0xFFFFFFFF if render_wave_id is None else int(render_wave_id)
        wf = _WaveFormatEx(1, ch, sr, sr * ch * sw, ch * sw, sw * 8, 0)
        res = winmm.waveOutOpen(ctypes.byref(hwo), wintypes.UINT(dev_id), ctypes.byref(wf), 0, 0, 0)
        if res != 0:
            raise OSError(f"waveOutOpen failed: MMRESULT {res}")
        with self._lock:
            self._active_hwo = hwo
        buf = ctypes.create_string_buffer(pcm, len(pcm))
        hdr = _WaveHdr()
        hdr.lpData = ctypes.cast(buf, ctypes.c_void_p)
        hdr.dwBufferLength = len(pcm)
        interrupted = False
        try:
            if winmm.waveOutPrepareHeader(hwo, ctypes.byref(hdr), ctypes.sizeof(hdr)) != 0:
                raise OSError("waveOutPrepareHeader failed")
            if winmm.waveOutWrite(hwo, ctypes.byref(hdr), ctypes.sizeof(hdr)) != 0:
                raise OSError("waveOutWrite failed")
            WHDR_DONE = 0x00000001
            while not (hdr.dwFlags & WHDR_DONE):
                if cancel.is_set():
                    winmm.waveOutReset(hwo)
                    interrupted = True
                    break
                time.sleep(0.015)
        finally:
            try:
                winmm.waveOutUnprepareHeader(hwo, ctypes.byref(hdr), ctypes.sizeof(hdr))
            except Exception:
                pass
            try:
                winmm.waveOutClose(hwo)
            except Exception:
                pass
        return interrupted

    def _play_posix(self, wav_path: Path, cancel: threading.Event) -> bool:
        cmd = ["afplay", str(wav_path)] if sys.platform == "darwin" else ["aplay", "-q", str(wav_path)]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with self._lock:
            self._active_proc = proc
        interrupted = False
        while proc.poll() is None:
            if cancel.is_set():
                proc.terminate()
                interrupted = True
                break
            time.sleep(0.02)
        return interrupted
