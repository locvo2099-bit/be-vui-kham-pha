import os
import sys
import threading
import time
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import recorder  # noqa: E402


class FakeStream:
    def __init__(self, rate, channels, cb):
        self.rate, self.channels, self.cb = rate, channels, cb
        self.running = True
        self.t = threading.Thread(target=self._run, daemon=True)
        self.t.start()

    def _run(self):
        n = int(self.rate * 0.05)
        k = 0
        while self.running:
            t = (np.arange(n) + k * n) / self.rate
            x = (0.3 * np.sin(2 * np.pi * 300 * t) * 32767).astype("<i2")
            x = np.repeat(x, self.channels)
            self.cb(x.tobytes(), n, None, 0)
            k += 1
            time.sleep(0.005)  # nhanh hơn thời gian thực

    def stop_stream(self):
        self.running = False
        self.t.join()

    def close(self):
        pass


class FakePA:
    paInt16, paContinue = 8, 0

    def __init__(self):
        pass

    def open(self, format, channels, rate, input, input_device_index, frames_per_buffer, stream_callback):
        return FakeStream(rate, channels, stream_callback)

    def terminate(self):
        pass


def test_record_to_disk_and_stop(tmp_path, monkeypatch):
    fake = FakePA
    monkeypatch.setattr(recorder, "pyaudio", type("M", (), {"PyAudio": fake, "paInt16": 8, "paContinue": 0}))
    rec = recorder.Recorder()
    tapped = []
    mic = recorder.Device(1, "Mic", 2, 48000)
    rec.start(mic, False, tap=lambda *a: tapped.append(a[2].size), raw_dir=str(tmp_path))
    time.sleep(0.5)
    assert os.path.getsize(tmp_path / "raw_0.pcm") > 0  # đang ghi thẳng xuống đĩa
    wav = str(tmp_path / "ghi_am.wav")
    dur = rec.stop(wav)
    assert rec.streams == [] and dur > 0.5 and tapped
    with wave.open(wav) as wf:
        assert wf.getframerate() == 16000 and wf.getnframes() > 8000
    assert not os.path.exists(tmp_path / "raw_0.pcm")  # file thô dọn sau khi ghép xong
