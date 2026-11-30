"""Ghi âm thẳng xuống ổ đĩa trong lúc họp, rồi ghép thành WAV 16 kHz theo từng khối nhỏ.

- Không giữ âm thanh trong RAM: họp bao lâu cũng được.
- App bị treo / tắt đột ngột thì file thô (raw_*.pcm) vẫn còn và khôi phục được bằng recover().
"""
from __future__ import annotations

import glob
import json
import os
import queue
import threading
import wave

import numpy as np

from . import audio

BLOCK_S = 30  # xử lý mỗi lần 30 giây âm thanh


class RawWriter:
    """Nhận các mẩu âm thanh mono (float32) và ghi int16 xuống file, trong một luồng riêng."""

    def __init__(self, path: str, rate: int, loopback: bool = False):
        self.path, self.rate, self.loopback = path, rate, loopback
        with open(path + ".json", "w", encoding="utf-8") as fh:
            json.dump({"rate": rate, "loopback": loopback}, fh)
        self._fh = open(path, "wb")
        self._q: queue.Queue = queue.Queue()
        self.written = 0  # số mẫu đã ghi
        self.error: Exception | None = None
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def write(self, t_end: float, mono: np.ndarray) -> None:
        """t_end: giây (tính từ lúc bắt đầu) tại thời điểm kết thúc mẩu âm thanh."""
        self._q.put((t_end, mono))

    def _run(self) -> None:
        while True:
            item = self._q.get()
            if item is None:
                break
            t_end, mono = item
            try:
                if self.loopback:
                    # loopback không gửi dữ liệu khi máy im lặng -> chèn khoảng lặng theo mốc thời gian
                    gap = int(round(t_end * self.rate)) - mono.size - self.written
                    if gap > self.rate // 10:
                        self._fh.write(np.zeros(gap, "<i2").tobytes())
                        self.written += gap
                pcm = (np.clip(mono, -1.0, 1.0) * 32767).astype("<i2")
                self._fh.write(pcm.tobytes())
                self.written += pcm.size
            except Exception as e:  # noqa: BLE001
                self.error = e

    def close(self) -> None:
        self._q.put(None)
        self._thread.join(timeout=30)
        self._fh.close()


def _resample_file(raw_path: str, rate: int, out_path: str) -> float:
    """Đổi file thô sang 16 kHz (int16) theo từng khối; trả về đỉnh biên độ."""
    data = np.memmap(raw_path, dtype="<i2", mode="r") if os.path.getsize(raw_path) else np.zeros(0, "<i2")
    block = rate * BLOCK_S
    peak = 0.0
    with open(out_path, "wb") as out:
        for i in range(0, data.size, block):
            x = data[i:i + block].astype(np.float32) / 32768.0
            y = audio.resample(x, rate)
            if y.size:
                peak = max(peak, float(np.max(np.abs(y))))
            out.write((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    del data
    import gc
    gc.collect()
    return peak


def finalize(raw_paths: list[str], wav_path: str) -> float:
    """Ghép các file thô (micro, âm thanh hệ thống) thành một WAV 16 kHz mono. Trả về số giây."""
    sr = audio.TARGET_SR
    tracks = []
    for p in raw_paths:
        meta = json.load(open(p + ".json", encoding="utf-8"))
        tmp = p + ".16k"
        peak = _resample_file(p, int(meta["rate"]), tmp)
        gain = 0.9 / peak if peak > 0.02 else 1.0  # chuẩn hoá từng kênh như audio.mix
        tracks.append((tmp, gain))
    length = max((os.path.getsize(t) // 2 for t, _ in tracks), default=0)
    maps = [(np.memmap(t, dtype="<i2", mode="r") if os.path.getsize(t) else np.zeros(0, "<i2"), g)
            for t, g in tracks]
    block = sr * BLOCK_S

    def mixed(i: int) -> np.ndarray:
        out = np.zeros(min(block, length - i), np.float32)
        for m, g in maps:
            seg = m[i:i + out.size].astype(np.float32) / 32768.0 * g
            out[: seg.size] += seg
        return out

    # lượt 1: tìm đỉnh để tránh vỡ tiếng; lượt 2: ghi file
    peak = max((float(np.max(np.abs(mixed(i)))) for i in range(0, length, block)), default=0.0)
    scale = 0.99 / peak if peak > 0.99 else 1.0
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        for i in range(0, length, block):
            wf.writeframes((np.clip(mixed(i) * scale, -1, 1) * 32767).astype("<i2").tobytes())
    maps.clear()  # đóng memmap trước khi xoá file (Windows khoá file đang mở)
    import gc
    gc.collect()
    for t, _ in tracks:
        try:
            os.remove(t)
        except OSError:
            pass
    return length / sr


def raw_files(folder: str) -> list[str]:
    return sorted(p for p in glob.glob(os.path.join(folder, "raw_*.pcm")) if os.path.exists(p + ".json"))


def cleanup(raw_paths: list[str]) -> None:
    for p in raw_paths:
        for f in (p, p + ".json"):
            try:
                os.remove(f)
            except OSError:
                pass


def recover(folder: str, wav_path: str) -> float:
    """Dựng lại file ghi âm từ file thô còn sót (khi app bị tắt giữa chừng)."""
    raws = raw_files(folder)
    if not raws:
        return 0.0
    dur = finalize(raws, wav_path)
    cleanup(raws)
    return dur
