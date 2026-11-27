"""Xử lý âm thanh thuần numpy: đổi tần số lấy mẫu, trộn kênh, ghép theo mốc thời gian, ghi WAV."""
from __future__ import annotations

import wave

import numpy as np

TARGET_SR = 16000  # Whisper dùng 16 kHz mono


def to_mono(frames: np.ndarray, channels: int) -> np.ndarray:
    data = frames.astype(np.float32)
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data


def resample(data: np.ndarray, src_sr: int, dst_sr: int = TARGET_SR) -> np.ndarray:
    if src_sr == dst_sr or data.size == 0:
        return data.astype(np.float32)
    n_out = int(round(data.size * dst_sr / src_sr))
    x_old = np.linspace(0.0, 1.0, num=data.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=n_out, endpoint=False)
    return np.interp(x_new, x_old, data).astype(np.float32)


def place_chunks(chunks: list[tuple[float, np.ndarray]], sr: int) -> np.ndarray:
    """Ghép các đoạn theo thời điểm nhận được.

    WASAPI loopback không gửi dữ liệu khi máy im lặng, nên phải chèn khoảng lặng
    dựa trên mốc thời gian để tiếng hệ thống khớp với tiếng micro.
    ``chunks``: danh sách (giây kể từ lúc bắt đầu tại thời điểm *kết thúc* đoạn, mẫu mono).
    """
    pieces: list[np.ndarray] = []
    cursor = 0
    for t_end, chunk in chunks:
        start = int(round(t_end * sr)) - chunk.size
        gap = start - cursor
        if gap > sr // 10:  # chỉ chèn lặng khi lệch > 100 ms, tránh rung do jitter
            pieces.append(np.zeros(gap, dtype=np.float32))
            cursor += gap
        pieces.append(chunk.astype(np.float32))
        cursor += chunk.size
    return np.concatenate(pieces) if pieces else np.zeros(0, dtype=np.float32)


def mix(tracks: list[np.ndarray]) -> np.ndarray:
    tracks = [t for t in tracks if t.size]
    if not tracks:
        return np.zeros(0, dtype=np.float32)
    length = max(t.size for t in tracks)
    out = np.zeros(length, dtype=np.float32)
    for t in tracks:
        peak = float(np.max(np.abs(t))) or 1.0
        # chuẩn hoá từng kênh để tiếng nhỏ (micro) không bị át bởi tiếng hệ thống
        out[: t.size] += t / peak * 0.9 if peak > 0.02 else t
    peak = float(np.max(np.abs(out)))
    if peak > 0.99:
        out /= peak / 0.99
    return out


def write_wav(path: str, data: np.ndarray, sr: int = TARGET_SR) -> None:
    pcm = (np.clip(data, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def int16_to_float(raw: bytes) -> np.ndarray:
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
