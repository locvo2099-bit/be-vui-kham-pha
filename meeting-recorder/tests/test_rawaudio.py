import json
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import rawaudio  # noqa: E402


def _tone(sec, rate, amp=0.3, f=440):
    t = np.arange(int(sec * rate)) / rate
    return (amp * np.sin(2 * np.pi * f * t)).astype(np.float32)


def test_writer_finalize_long_recording_with_loopback_gaps(tmp_path):
    mic = rawaudio.RawWriter(str(tmp_path / "raw_0.pcm"), 48000)
    lb = rawaudio.RawWriter(str(tmp_path / "raw_1.pcm"), 44100, loopback=True)
    step_m, step_l = 2400, 2205  # 50 ms
    total = 70  # giây (> 2 khối 30 s)
    tm = _tone(total, 48000, 0.05)
    for i in range(0, tm.size, step_m):
        mic.write((i + step_m) / 48000, tm[i:i + step_m])
    tl = _tone(10, 44100, 0.5, 220)
    for i in range(0, tl.size, step_l):  # tiếng hệ thống chỉ có từ giây 40 -> 50
        lb.write(40 + (i + step_l) / 44100, tl[i:i + step_l])
    mic.close()
    lb.close()
    wav = str(tmp_path / "out.wav")
    dur = rawaudio.finalize([mic.path, lb.path], wav)
    assert abs(dur - total) < 0.1
    with wave.open(wav) as wf:
        assert wf.getframerate() == 16000
        x = np.frombuffer(wf.readframes(wf.getnframes()), "<i2").astype(np.float32) / 32768
    rms = lambda a, b: float(np.sqrt(np.mean(x[a * 16000:b * 16000] ** 2)))  # noqa: E731
    assert rms(41, 49) > rms(10, 30) * 1.2  # đoạn có tiếng hệ thống nằm đúng chỗ (giây 40-50)
    assert np.max(np.abs(x)) <= 0.995
    assert not os.path.exists(mic.path + ".16k")


def test_recover_leftover_raw(tmp_path):
    w = rawaudio.RawWriter(str(tmp_path / "raw_0.pcm"), 16000)
    sig = _tone(3, 16000)
    w.write(3.0, sig)
    w.close()
    assert rawaudio.raw_files(str(tmp_path))
    dur = rawaudio.recover(str(tmp_path), str(tmp_path / "ghi_am.wav"))
    assert abs(dur - 3) < 0.01 and not rawaudio.raw_files(str(tmp_path))
    assert json.load(open(tmp_path / "raw_0.pcm.json")) if os.path.exists(tmp_path / "raw_0.pcm.json") else True
