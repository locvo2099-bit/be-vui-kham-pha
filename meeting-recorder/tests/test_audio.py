import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import audio  # noqa: E402


def test_resample_length():
    x = np.ones(48000, dtype=np.float32)
    assert audio.resample(x, 48000).size == 16000


def test_to_mono_stereo():
    x = np.array([1, 3, 2, 4], dtype=np.float32)
    assert np.allclose(audio.to_mono(x, 2), [2, 3])


def test_place_chunks_inserts_silence_gap():
    sr = 1000
    c = np.ones(100, dtype=np.float32)
    out = audio.place_chunks([(0.1, c), (1.1, c)], sr)  # đoạn 2 kết thúc ở 1.1s
    assert out.size == 1100
    assert out[100:1000].sum() == 0
    assert out[1000:].sum() == 100


def test_place_chunks_ignores_jitter():
    sr = 1000
    c = np.ones(100, dtype=np.float32)
    out = audio.place_chunks([(0.1, c), (0.25, c)], sr)
    assert out.size == 200


def test_mix_and_write(tmp_path):
    a = np.full(16000, 0.5, dtype=np.float32)
    b = np.full(8000, 0.01, dtype=np.float32)
    m = audio.mix([a, b])
    assert m.size == 16000 and np.max(np.abs(m)) <= 0.99 + 1e-6
    p = tmp_path / "x.wav"
    audio.write_wav(str(p), m)
    with wave.open(str(p)) as wf:
        assert wf.getframerate() == 16000 and wf.getnframes() == 16000
