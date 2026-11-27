import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import claude_bridge  # noqa: E402
from bienban.transcriber import Segment  # noqa: E402


def test_prompt_contains_transcript_and_schema():
    p = claude_bridge.build_prompt([Segment(65, 70, "Chốt nhà cung cấp ABC")], "vi+ja", "Họp Q1",
                                   [{"t": 3, "lang": "ja", "text": "了解です", "translation": "Đã hiểu"}])
    assert "[00:01:05] Chốt nhà cung cấp ABC" in p and '"action_items"' in p
    assert "SONG NGỮ" in p and "Họp Q1" in p and "了解です → Đã hiểu" in p


def test_parse_reply_with_markdown_and_chatter():
    reply = ('Dưới đây là ký lục:\n```json\n{"title": "Họp Q1", "summary": "Tóm tắt",\n'
             '"decisions": ["Chọn ABC"], "action_items": [{"task": "Gửi báo giá", "owner": "Nam", '
             '"due": "15/12"}], "topics": [], "open_issues": []}\n```\nCần chỉnh gì thêm cứ nói nhé.')
    m = claude_bridge.parse_reply(reply)
    assert m.title == "Họp Q1" and m.action_items[0].owner == "Nam" and m.method == "ai:Claude"


def test_parse_reply_errors():
    with pytest.raises(ValueError, match="JSON"):
        claude_bridge.parse_reply("Xin chào, tôi là Claude")
    with pytest.raises(ValueError):
        claude_bridge.parse_reply("   ")
