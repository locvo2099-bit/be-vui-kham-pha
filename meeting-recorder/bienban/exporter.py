"""Xuất ký lục cuộc họp ra file Word (.docx)."""
from __future__ import annotations

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .minutes import Minutes
from .transcriber import Segment, fmt_time

LABELS = {
    "vi": {
        "doc": "KÝ LỤC CUỘC HỌP", "info": "I. THÔNG TIN CUỘC HỌP", "title": "Nội dung cuộc họp",
        "date": "Ngày", "time": "Thời gian", "location": "Địa điểm", "chair": "Chủ trì",
        "secretary": "Thư ký", "participants": "Thành phần tham dự", "summary": "II. TÓM TẮT",
        "topics": "III. NỘI DUNG CHÍNH", "decisions": "IV. CÁC QUYẾT ĐỊNH",
        "actions": "V. CÔNG VIỆC CẦN THỰC HIỆN", "no": "STT", "task": "Công việc",
        "owner": "Người phụ trách", "due": "Thời hạn", "issues": "VI. VẤN ĐỀ CÒN TỒN ĐỌNG",
        "none": "(Không có)", "sign_chair": "CHỦ TRÌ", "sign_sec": "THƯ KÝ",
        "sign_hint": "(Ký, ghi rõ họ tên)", "appendix": "PHỤ LỤC: BẢN GHI LỜI NÓI",
        "footer_ai": "Ký lục được lập tự động bằng AI offline ({m}), cần người kiểm tra lại trước khi ban hành.",
        "footer_quick": "Ký lục được lập tự động (chế độ nhanh), cần người kiểm tra lại trước khi ban hành.",
    },
    "ja": {
        "doc": "議事録", "info": "1. 会議情報", "title": "議題", "date": "日付", "time": "時間",
        "location": "場所", "chair": "議長", "secretary": "書記", "participants": "出席者",
        "summary": "2. 概要", "topics": "3. 議事内容", "decisions": "4. 決定事項",
        "actions": "5. アクションアイテム", "no": "No.", "task": "タスク", "owner": "担当者",
        "due": "期限", "issues": "6. 未解決事項", "none": "(なし)", "sign_chair": "議長",
        "sign_sec": "書記", "sign_hint": "(署名)", "appendix": "付録：発言記録",
        "footer_ai": "本議事録はオフラインAI ({m}) により自動作成されました。発行前に内容をご確認ください。",
        "footer_quick": "本議事録は自動作成されました(簡易モード)。発行前に内容をご確認ください。",
        "live": "付録：リアルタイム翻訳",
    },
}
LABELS["vi"]["live"] = "PHỤ LỤC: PHỤ ĐỀ DỊCH TRỰC TIẾP"
# Song ngữ: ghép nhãn tiếng Việt và tiếng Nhật
LABELS["vi+ja"] = {
    k: (LABELS["vi"][k] if k in ("no", "none") or LABELS["vi"][k] == LABELS["ja"][k]
        else f"{LABELS['vi'][k]}{chr(10) if k.startswith('footer') else ' / '}{LABELS['ja'][k]}")
    for k in LABELS["vi"]
}

FONT_LATIN = "Times New Roman"
FONT_EAST_ASIA = "Yu Mincho"  # có sẵn trên Windows 10/11, hiển thị tốt chữ Nhật


def _set_font(run, size: float | None = None, bold: bool | None = None, color: RGBColor | None = None):
    run.font.name = FONT_LATIN
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), FONT_EAST_ASIA)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def _para(doc_or_cell, text: str = "", size: float = 13, bold: bool = False, align=None, style=None,
          italic: bool = False, space_after: float = 4):
    p = doc_or_cell.add_paragraph(style=style) if style else doc_or_cell.add_paragraph()
    if text:
        r = p.add_run(text)
        _set_font(r, size, bold)
        r.italic = italic
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def _heading(doc, text: str):
    p = _para(doc, text, size=13, bold=True, space_after=6)
    p.paragraph_format.space_before = Pt(10)
    return p


def _bullets(doc, items: list[str], none_text: str):
    if not items:
        _para(doc, none_text, italic=True)
    for it in items:
        _para(doc, it, style="List Bullet")


def export_docx(path: str, m: Minutes, segments: list[Segment] | None = None, lang: str = "vi",
                include_transcript: bool = True, live: list[dict] | None = None) -> str:
    L = LABELS.get(lang, LABELS["vi"])
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)  # A4
    sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = FONT_LATIN, Pt(13)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT_EAST_ASIA)

    _para(doc, L["doc"], size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    if m.title:
        _para(doc, m.title, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)

    _heading(doc, L["info"])
    info = [(L["title"], m.title), (L["date"], m.date), (L["time"], m.time), (L["location"], m.location),
            (L["chair"], m.chair), (L["secretary"], m.secretary), (L["participants"], m.participants)]
    table = doc.add_table(rows=0, cols=2)
    table.style = "Table Grid"
    for label, value in info:
        if not value:
            continue
        row = table.add_row().cells
        row[0].width, row[1].width = Cm(5), Cm(11)
        _set_font(row[0].paragraphs[0].add_run(label), 12, True)
        _set_font(row[1].paragraphs[0].add_run(value), 12)

    _heading(doc, L["summary"])
    _para(doc, m.summary or L["none"], italic=not m.summary, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    _heading(doc, L["topics"])
    if not m.topics:
        _para(doc, L["none"], italic=True)
    for i, t in enumerate(m.topics, 1):
        _para(doc, f"{i}. {t.title}", bold=True)
        _bullets(doc, t.points, L["none"])

    _heading(doc, L["decisions"])
    _bullets(doc, m.decisions, L["none"])

    _heading(doc, L["actions"])
    if not m.action_items:
        _para(doc, L["none"], italic=True)
    else:
        t = doc.add_table(rows=1, cols=4)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = [Cm(1.3), Cm(8.2), Cm(3.5), Cm(3.0)]
        for cell, text, w in zip(t.rows[0].cells, (L["no"], L["task"], L["owner"], L["due"]), widths):
            cell.width = w
            _set_font(cell.paragraphs[0].add_run(text), 12, True)
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for i, a in enumerate(m.action_items, 1):
            cells = t.add_row().cells
            for cell, text, w in zip(cells, (str(i), a.task, a.owner, a.due), widths):
                cell.width = w
                _set_font(cell.paragraphs[0].add_run(text), 12)
            cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    _heading(doc, L["issues"])
    _bullets(doc, m.open_issues, L["none"])

    # chữ ký
    _para(doc, space_after=12)
    sign = doc.add_table(rows=3, cols=2)
    for col, (role, name) in enumerate(((L["sign_sec"], m.secretary), (L["sign_chair"], m.chair))):
        for row, (text, bold, italic) in enumerate(((role, True, False), (L["sign_hint"], False, True),
                                                    ("\n\n\n" + (name or ""), True, False))):
            p = sign.cell(row, col).paragraphs[0]
            r = p.add_run(text)
            _set_font(r, 12, bold)
            r.italic = italic
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    footer = (L["footer_ai"].replace("{m}", m.method[3:]) if m.method.startswith("ai:") else L["footer_quick"])
    p = sec.footer.paragraphs[0]
    _set_font(p.add_run(footer), 9, color=RGBColor(0x80, 0x80, 0x80))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if include_transcript and segments:
        doc.add_page_break()
        _para(doc, L["appendix"], size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
        for s in segments:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            _set_font(p.add_run(f"[{fmt_time(s.start)}] "), 10, True, RGBColor(0x44, 0x66, 0xAA))
            _set_font(p.add_run(s.text), 11)

    if include_transcript and live and any(x.get("translation") for x in live):
        doc.add_page_break()
        _para(doc, L["live"], size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
        t = doc.add_table(rows=0, cols=3)
        t.style = "Table Grid"
        for x in live:
            cells = t.add_row().cells
            for cell, text, w in zip(cells, (fmt_time(x.get("t", 0)), x.get("text", ""), x.get("translation", "")),
                                     (Cm(2.0), Cm(7.0), Cm(7.0))):
                cell.width = w
                _set_font(cell.paragraphs[0].add_run(text), 10)

    doc.save(path)
    return path


def export_txt(path: str, segments: list[Segment]) -> str:
    with open(path, "w", encoding="utf-8-sig") as fh:  # BOM để Notepad cũ đọc đúng tiếng Việt
        for s in segments:
            fh.write(f"[{fmt_time(s.start)} - {fmt_time(s.end)}] {s.text}\n")
    return path
