import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import summarizer  # noqa: E402
from bienban.minutes import Minutes  # noqa: E402
from bienban.transcriber import Segment  # noqa: E402

SEGS = [
    Segment(0, 5, "Hôm nay chúng ta họp về kế hoạch ra mắt sản phẩm mới vào tháng sau."),
    Segment(5, 10, "Anh Nam cần phải hoàn thành báo cáo ngân sách trước ngày 15/12."),
    Segment(10, 15, "Chúng ta thống nhất chọn nhà cung cấp ABC cho đợt sản xuất đầu tiên."),
    Segment(15, 20, "田中さんは来週までに見積もりを送ってください、お願いします。"),
    Segment(20, 25, "Ngân sách marketing cho sản phẩm mới vẫn chưa được chốt cụ thể."),
]


def test_quick_summary_finds_actions_and_decisions():
    m = summarizer.summarize_quick(SEGS)
    assert m.method == "nhanh"
    assert any("báo cáo ngân sách" in a.task for a in m.action_items)
    assert any(a.due == "trước ngày 15/12." or "15/12" in a.due for a in m.action_items)
    assert any("見積もり" in a.task for a in m.action_items)
    assert any("thống nhất" in d for d in m.decisions)
    assert m.summary and m.topics


def test_chunking_splits_long_transcript():
    segs = [Segment(i, i + 1, "x" * 100) for i in range(200)]
    chunks = summarizer.chunk_transcript(segs, limit=2000)
    assert len(chunks) > 5 and all(len(c) <= 2200 for c in chunks)


def test_parse_json_with_noise():
    assert summarizer.parse_json('Kết quả:\n```json\n{"title": "A"}\n```') == {"title": "A"}


def test_normalize_handles_bad_shapes():
    d = summarizer._normalize({"title": "T", "action_items": ["làm X", {"task": "Y", "owner": None}],
                               "topics": ["bad", {"title": "Z", "points": ["p"]}], "decisions": "x"})
    assert d["action_items"] == [{"task": "làm X", "owner": "", "due": ""}, {"task": "Y", "owner": "", "due": ""}]
    assert d["topics"] == [{"title": "Z", "points": ["p"]}] and d["decisions"] == []
    assert Minutes.from_dict(d).title == "T"


class FakeClient:
    def __init__(self):
        self.calls = 0

    def chat_json(self, model, system, user):
        self.calls += 1
        return {"title": f"Họp {self.calls}", "summary": "s", "topics": [], "decisions": ["d"],
                "action_items": [{"task": "t", "owner": "Nam", "due": "15/12"}], "open_issues": []}


def test_llm_map_reduce(monkeypatch):
    monkeypatch.setattr(summarizer, "CHUNK_CHARS", 100)
    segs = [Segment(i, i + 1, "nội dung cuộc họp dài " * 3) for i in range(10)]
    fc = FakeClient()
    m = summarizer.summarize_llm(segs, fc, "qwen2.5:7b")
    assert fc.calls > 2  # nhiều phần + 1 lần tổng hợp
    assert m.method == "ai:qwen2.5:7b" and m.action_items[0].owner == "Nam"


def test_editable_text_roundtrip():
    m = summarizer.summarize_llm(SEGS, FakeClient(), "m")
    text = m.to_editable_text().replace("- t | Nam | 15/12", "- Gửi báo giá | Lan | 20/12")
    m.update_from_text(text)
    assert m.action_items[0].owner == "Lan" and m.decisions == ["d"] and m.summary == "s"
