import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban.summarizer import OllamaClient, summarize_llm  # noqa: E402
from bienban.transcriber import Segment  # noqa: E402

SEEN = []


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send({"models": [{"name": "qwen2.5:7b"}]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append(req)
        content = json.dumps({"title": "Họp Q1", "summary": "Tóm tắt", "decisions": ["Chọn ABC"],
                              "action_items": [{"task": "Gửi báo giá", "owner": "Nam", "due": "15/12"}]},
                             ensure_ascii=False)
        self._send({"message": {"role": "assistant", "content": content}})


def test_real_http_roundtrip():
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        c = OllamaClient(f"http://127.0.0.1:{srv.server_port}")
        assert c.available() and c.has_model("qwen2.5:7b") and not c.has_model("x")
        m = summarize_llm([Segment(0, 1, "Chọn ABC, Nam gửi báo giá trước 15/12")], c, "qwen2.5:7b", "ja")
        assert m.action_items[0].owner == "Nam" and m.decisions == ["Chọn ABC"]
        assert SEEN[0]["format"] == "json" and "tiếng Nhật" in SEEN[0]["messages"][0]["content"]
    finally:
        srv.shutdown()


def test_unavailable():
    assert not OllamaClient("http://127.0.0.1:9").available()
