import os
import sys

from docx import Document

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bienban.exporter import export_docx, export_txt  # noqa: E402
from bienban.minutes import ActionItem, Minutes, Topic  # noqa: E402
from bienban.transcriber import Segment  # noqa: E402


def _m():
    return Minutes(title="Kế hoạch Q1", date="27/11/2026", location="Phòng họp 3", chair="Ông A",
                   summary="Tóm tắt cuộc họp.", topics=[Topic("Ngân sách", ["Tăng 10%"])],
                   decisions=["Chọn nhà cung cấp ABC"],
                   action_items=[ActionItem("Gửi báo giá 見積もり", "田中", "15/12")], method="ai:qwen2.5:7b")


def test_docx_vi(tmp_path):
    p = str(tmp_path / "a.docx")
    export_docx(p, _m(), [Segment(0, 3, "Xin chào"), Segment(65, 70, "こんにちは")])
    d = Document(p)
    text = "\n".join(par.text for par in d.paragraphs)
    assert "KÝ LỤC CUỘC HỌP" in text and "Chọn nhà cung cấp ABC" in text
    assert "[00:01:05] こんにちは" in text
    cells = [c.text for t in d.tables for r in t.rows for c in r.cells]
    assert "田中" in cells and "Phòng họp 3" in cells
    assert "qwen2.5:7b" in d.sections[0].footer.paragraphs[0].text


def test_docx_ja_empty_sections(tmp_path):
    p = str(tmp_path / "b.docx")
    export_docx(p, Minutes(title="定例会議", method="nhanh"), None, lang="ja")
    text = "\n".join(par.text for par in Document(p).paragraphs)
    assert "議事録" in text and "(なし)" in text


def test_txt(tmp_path):
    p = str(tmp_path / "t.txt")
    export_txt(p, [Segment(0, 2, "Chào")])
    assert open(p, encoding="utf-8-sig").read() == "[00:00:00 - 00:00:02] Chào\n"


def test_docx_bilingual_with_live(tmp_path):
    p = str(tmp_path / "c.docx")
    live = [{"t": 5, "lang": "ja", "text": "了解です", "translation": "Đã hiểu"}]
    export_docx(p, _m(), [Segment(0, 3, "Xin chào")], lang="vi+ja", live=live)
    d = Document(p)
    text = "\n".join(par.text for par in d.paragraphs)
    assert "KÝ LỤC CUỘC HỌP / 議事録" in text and "PHỤ ĐỀ DỊCH TRỰC TIẾP / 付録" in text
    cells = [c.text for t in d.tables for r in t.rows for c in r.cells]
    assert "了解です" in cells and "Đã hiểu" in cells
    assert "qwen2.5:7b" in d.sections[0].footer.paragraphs[0].text
