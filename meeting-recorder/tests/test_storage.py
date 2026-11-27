import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban import storage  # noqa: E402
from bienban.minutes import Minutes  # noqa: E402
from bienban.transcriber import Segment  # noqa: E402


def test_roundtrip(tmp_path):
    m = storage.new_meeting(str(tmp_path), "Họp: dự án/ABC?")
    assert "Họp dự ánABC" in m.folder
    m.segments = [Segment(0, 1, "xin chào", "vi")]
    m.minutes = Minutes(title="T")
    m.save()
    again = storage.list_meetings(str(tmp_path))
    assert len(again) == 1 and again[0].segments[0].text == "xin chào" and again[0].minutes.title == "T"
    m2 = storage.new_meeting(str(tmp_path), "Họp: dự án/ABC?")
    assert m2.folder != m.folder
