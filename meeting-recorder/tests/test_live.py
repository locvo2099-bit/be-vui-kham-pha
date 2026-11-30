import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import live, translator  # noqa: E402

SR = 16000


def tone(sec, amp=0.2):
    t = np.arange(int(sec * SR)) / SR
    return (amp * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def silence(sec):
    return np.random.default_rng(0).normal(0, 0.001, int(sec * SR)).astype(np.float32)


def test_segmenter_splits_on_silence_in_small_feeds():
    sig = np.concatenate([silence(1), tone(1.5), silence(1), tone(2), silence(1)])
    seg = live.UtteranceSegmenter()
    outs = []
    for i in range(0, sig.size, 6400):  # đưa vào từng mẩu 0.4s như khi chạy thật
        outs += seg.feed(sig[i:i + 6400])
    assert len(outs) == 2
    assert 1.5 <= outs[0].size / SR <= 2.6 and 2.0 <= outs[1].size / SR <= 3.1


def test_segmenter_ignores_clicks_and_cuts_long_speech():
    seg = live.UtteranceSegmenter(max_len_s=4)
    assert seg.feed(np.concatenate([silence(1), tone(0.1), silence(1)])) == []
    outs = seg.feed(np.concatenate([tone(9), silence(1)]))
    assert len(outs) == 3 and all(o.size / SR <= 4.1 for o in outs)


def test_render_window_places_and_clips():
    c = np.ones(SR // 2, np.float32)  # 0.5s kết thúc tại 1.2s -> nằm ở [0.7, 1.2]
    w = live.render_window([(1.2, c)], 1.0, 2.0)
    assert w.size == SR and w[: int(0.2 * SR)].sum() == int(0.2 * SR) and w[int(0.25 * SR):].sum() == 0


def test_hallucination_filter():
    assert live.is_hallucination("Hẹn gặp lại các bạn trong video sau")
    assert live.is_hallucination("ご視聴ありがとうございました")
    assert not live.is_hallucination("Chúng ta chốt nhà cung cấp ABC")


def test_target_and_clean():
    assert translator.target_for("ja") == "vi" and translator.target_for("vi") == "ja"
    assert translator.clean_output('Bản dịch: "Tôi sẽ gửi báo giá"\nGiải thích...') == "Tôi sẽ gửi báo giá"
    assert translator.clean_output("「承知しました」") == "承知しました"


class H(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        H.seen.append(req)
        body = json.dumps({"message": {"content": "来週までに見積もりを送ります"}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def test_translator_http():
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        tr = translator.OllamaTranslator("qwen2.5:7b", f"http://127.0.0.1:{srv.server_port}", "Nam, ABC")
        out = tr.translate("Tuần sau tôi gửi báo giá", "vi", ["Câu trước"])
        assert out == "来週までに見積もりを送ります"
        sys_msg = H.seen[0]["messages"][0]["content"]
        assert "tiếng Nhật" in sys_msg and "Nam, ABC" in sys_msg
        assert "Câu trước" in H.seen[0]["messages"][1]["content"]
    finally:
        srv.shutdown()


class FakeRec:
    def __init__(self):
        self.t = 0.0

    def elapsed(self):
        return self.t


class FakeSeg:
    def __init__(self, text):
        self.text, self.no_speech_prob = text, 0.1


class FakeModel:
    def detect_language(self, a):
        return "ja", 0.9, [("ja", 0.7), ("vi", 0.2)]

    def transcribe(self, a, **kw):
        assert kw["language"] == "ja"
        return [FakeSeg("見積もりを送ります")], None


class FakeTr:
    def translate(self, text, lang, ctx):
        return "Tôi sẽ gửi báo giá"


def test_live_session_end_to_end():
    rec = FakeRec()
    got = []
    done = threading.Event()

    def on_line(line):
        got.append((line.text, line.translation))
        if line.translation:
            done.set()

    s = live.LiveSession(rec, FakeModel(), FakeTr(), "vi+ja", on_line)
    sig = np.concatenate([silence(0.5), tone(1.5), silence(1.2)])
    # nguồn 0: micro 48 kHz gửi từng mẩu 50ms
    sig48 = np.repeat(sig, 3)
    step = 2400
    for i in range(0, sig48.size, step):
        s.push(0, (i + step) / 48000, sig48[i:i + step], 48000)
    s.start()
    rec.t = sig.size / SR + 0.5
    assert done.wait(5)
    s.stop()
    assert got[0] == ("見積もりを送ります", "") and got[-1] == ("見積もりを送ります", "Tôi sẽ gửi báo giá")


def test_segmenter_quiet_microphone():
    rng = np.random.default_rng(1)
    noise = lambda sec: rng.normal(0, 0.0004, int(sec * SR)).astype(np.float32)  # noqa: E731
    sig = np.concatenate([noise(2), tone(1.5, amp=0.006), noise(1.2)])
    seg = live.UtteranceSegmenter()
    outs = []
    for i in range(0, sig.size, 6400):
        outs += seg.feed(sig[i:i + 6400])
    assert len(outs) == 1
