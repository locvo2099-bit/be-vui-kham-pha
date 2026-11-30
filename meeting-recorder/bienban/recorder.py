"""Ghi âm micro và âm thanh hệ thống (loa) cùng lúc trên Windows.

Dùng PyAudioWPatch (bản PyAudio có WASAPI loopback) để thu được tiếng người
khác trong Zoom / Teams / Google Meet. Trên hệ điều hành khác chỉ ghi micro.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

import numpy as np

from . import audio
from .rawaudio import RawWriter, cleanup, finalize

try:
    import pyaudiowpatch as pyaudio  # type: ignore

    HAS_LOOPBACK = True
except ImportError:  # máy không phải Windows
    try:
        import pyaudio  # type: ignore
    except ImportError:
        pyaudio = None
    HAS_LOOPBACK = False


@dataclass
class Device:
    index: int
    name: str
    channels: int
    rate: int
    loopback: bool = False


class _Stream:
    def __init__(self, pa, dev: Device, t0: float, index: int = 0, tap=None, raw_path: str = ""):
        self.dev = dev
        self.index = index
        self.tap = tap  # hàm nhận âm thanh trực tiếp cho phụ đề dịch
        self.t0 = t0
        self.level = 0.0
        self.paused = False
        self.raw_path = raw_path
        self.writer = RawWriter(raw_path, dev.rate, dev.loopback)
        self.stream = pa.open(
            format=pyaudio.paInt16,
            channels=dev.channels,
            rate=dev.rate,
            input=True,
            input_device_index=dev.index,
            frames_per_buffer=int(dev.rate * 0.05),
            stream_callback=self._callback,
        )

    def _callback(self, in_data, frame_count, time_info, status):
        mono = audio.to_mono(audio.int16_to_float(in_data), self.dev.channels)
        if mono.size:
            self.level = float(np.sqrt(np.mean(mono**2)))
        if not self.paused:
            t = time.monotonic() - self.t0
            self.writer.write(t, mono)
            if self.tap is not None:
                self.tap(self.index, t, mono, self.dev.rate)
        return (None, pyaudio.paContinue)

    def stop(self) -> None:
        try:
            self.stream.stop_stream()
            self.stream.close()
        finally:
            self.writer.close()


class Recorder:
    def __init__(self) -> None:
        if pyaudio is None:
            raise RuntimeError("Chưa cài thư viện ghi âm (PyAudioWPatch).")
        self.pa = pyaudio.PyAudio()
        self.streams: list[_Stream] = []
        self.started_at: float | None = None
        self._paused_total = 0.0
        self._pause_start: float | None = None

    # ---- liệt kê thiết bị -------------------------------------------------
    def microphones(self) -> list[Device]:
        devs = []
        default = None
        try:
            default = self.pa.get_default_input_device_info()["index"]
        except (OSError, IOError):
            pass
        for i in range(self.pa.get_device_count()):
            info = self.pa.get_device_info_by_index(i)
            if info.get("maxInputChannels", 0) < 1 or info.get("isLoopbackDevice"):
                continue
            if HAS_LOOPBACK:
                api = self.pa.get_host_api_info_by_index(info["hostApi"])["type"]
                if api != pyaudio.paWASAPI:
                    continue
            devs.append(Device(i, info["name"], min(2, info["maxInputChannels"]), int(info["defaultSampleRate"])))
        devs.sort(key=lambda d: d.index != default)
        return devs

    def default_loopback(self) -> Device | None:
        if not HAS_LOOPBACK:
            return None
        try:
            wasapi = self.pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            speakers = self.pa.get_device_info_by_index(wasapi["defaultOutputDevice"])
            if not speakers.get("isLoopbackDevice"):
                for lb in self.pa.get_loopback_device_info_generator():
                    if speakers["name"] in lb["name"]:
                        speakers = lb
                        break
                else:
                    return None
            return Device(speakers["index"], speakers["name"], max(1, speakers["maxInputChannels"]),
                          int(speakers["defaultSampleRate"]), loopback=True)
        except (OSError, IOError, LookupError):
            return None

    # ---- điều khiển ------------------------------------------------------
    def start(self, mic: Device | None, system_audio: bool, tap=None, raw_dir: str = ".") -> None:
        devices = [d for d in (mic, self.default_loopback() if system_audio else None) if d]
        if not devices:
            raise RuntimeError("Không tìm thấy thiết bị ghi âm nào.")
        self.started_at = time.monotonic()
        self._paused_total = 0.0
        os.makedirs(raw_dir, exist_ok=True)
        self.streams = []
        try:
            for i, d in enumerate(devices):
                self.streams.append(_Stream(self.pa, d, self.started_at, i, tap,
                                            os.path.join(raw_dir, f"raw_{i}.pcm")))
        except Exception:
            self.abort()
            raise

    def pause(self, paused: bool) -> None:
        for s in self.streams:
            s.paused = paused
        now = time.monotonic()
        if paused:
            self._pause_start = now
        elif self._pause_start is not None:
            self._paused_total += now - self._pause_start
            for s in self.streams:  # dịch mốc thời gian để loopback không chèn khoảng lặng thừa
                s.t0 += now - self._pause_start
            self._pause_start = None

    def elapsed(self) -> float:
        if self.started_at is None:
            return 0.0
        end = self._pause_start or time.monotonic()
        return end - self.started_at - self._paused_total

    def levels(self) -> dict[str, float]:
        return {("Hệ thống" if s.dev.loopback else "Micro"): s.level for s in self.streams}

    def stop(self, wav_path: str) -> float:
        """Dừng ghi và ghép file. File thô chỉ bị xoá khi đã ghép thành công."""
        streams, self.streams = self.streams, []
        for st in streams:
            try:
                st.stop()
            except Exception:  # noqa: BLE001 - vẫn cố lưu những gì đã ghi
                pass
        raws = [st.raw_path for st in streams]
        duration = finalize(raws, wav_path)
        cleanup(raws)
        return duration

    def abort(self) -> None:
        streams, self.streams = self.streams, []
        for st in streams:
            try:
                st.stop()
            except Exception:  # noqa: BLE001
                pass

    def close(self) -> None:
        self.pa.terminate()
