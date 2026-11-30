import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import transcriber  # noqa: E402

CALLS = []


class FakeModel:
    def __init__(self, name, device, compute_type, download_root, local_files_only=False, **kw):
        if device == "cuda":
            raise RuntimeError("cudnn64_9.dll not found")
        self.device = device

    def transcribe(self, path, **kw):
        CALLS.append(kw)
        segs = [SimpleNamespace(start=0.0, end=2.0, text=" Xin chào "), SimpleNamespace(start=2, end=4, text=" ")]
        return iter(segs), SimpleNamespace(duration=4.0, language="vi")


def test_transcribe_falls_back_to_cpu(monkeypatch):
    import faster_whisper
    monkeypatch.setattr(faster_whisper, "WhisperModel", FakeModel)
    msgs = []
    segs = transcriber.transcribe("x.wav", "small", "cuda", "float16", "vi+ja", "Nam, ABC",
                                  lambda f, m: msgs.append(m))
    assert [s.text for s in segs] == ["Xin chào"] and segs[0].lang == "vi"
    assert CALLS[-1]["multilingual"] is True and CALLS[-1]["language"] is None
    assert CALLS[-1]["hotwords"] == "Nam, ABC"
    assert any("CPU" in m for m in msgs)
