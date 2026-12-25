# -*- coding: utf-8 -*-
"""智学伴文档的 Word 排版公共函数（python-docx）。

不依赖第三方模板，统一控制中英文字体、标题、表格、代码块、图示、页眉页脚与目录。
"""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Emu

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "images"
FONT_CN = "宋体"
FONT_HEAD = "黑体"
FONT_EN = "Times New Roman"
FONT_CODE = "Consolas"
COLOR_TEXT = RGBColor(0x23, 0x29, 0x46)
COLOR_MUTED = RGBColor(0x6B, 0x72, 0x88)
COLOR_PRIMARY = RGBColor(0x37, 0x30, 0xA3)
COLOR_VIOLET = RGBColor(0x4F, 0x46, 0xE5)
COLOR_BLUE = RGBColor(0x02, 0x84, 0xC7)
CONTENT_WIDTH = 15.4


def cn(run, size=None, bold=None, color=None, cn_font=FONT_CN, en_font=FONT_EN, italic=None):
    """同时指定西文与中文（eastAsia）字体。"""
    run.font.name = en_font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), en_font)
    rfonts.set(qn("w:hAnsi"), en_font)
    rfonts.set(qn("w:eastAsia"), cn_font)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    return run


def set_cell_shading(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=90, bottom=90, left=120, right=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for key, value in (("top", top), ("bottom", bottom), ("start", left), ("end", right), ("left", left), ("right", right)):
        node = tc_mar.find(qn("w:" + key))
        if node is None:
            node = OxmlElement("w:" + key)
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color="D9DCF0", sz=4):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = borders.find(qn("w:" + edge))
        if el is None:
            el = OxmlElement("w:" + edge)
            borders.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:tblHeader")) is None:
        el = OxmlElement("w:tblHeader")
        el.set(qn("w:val"), "true")
        tr_pr.append(el)


def set_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:cantSplit")) is None:
        tr_pr.append(OxmlElement("w:cantSplit"))


def add_paragraph_shading(paragraph, fill: str, border_color: str = None):
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    p_pr.append(shd)
    if border_color:
        borders = OxmlElement("w:pBdr")
        for edge in ("top", "left", "bottom", "right"):
            el = OxmlElement("w:" + edge)
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:space"), "4")
            el.set(qn("w:color"), border_color)
            borders.append(el)
        p_pr.append(borders)


def add_paragraph_border(paragraph, edge="bottom", color="C7D2FE", sz=12, space=2):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = p_pr.first_child_found_in("w:pBdr")
    if p_bdr is None:
        p_bdr = OxmlElement("w:pBdr")
        p_pr.append(p_bdr)
    el = OxmlElement("w:" + edge)
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), str(space))
    el.set(qn("w:color"), color)
    p_bdr.append(el)


def set_repeat_header_footer(section, header_text: str):
    section.different_first_page_header_footer = True
    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hr = hp.add_run(header_text)
    cn(hr, size=8.5, color=COLOR_MUTED)
    add_paragraph_border(hp, "bottom", "E4E7F5", 4, 4)

    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    def add_page_field(paragraph, instr):
        run = paragraph.add_run()
        cn(run, size=8.5, color=COLOR_MUTED)
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr_el = OxmlElement("w:instrText")
        instr_el.set(qn("xml:space"), "preserve")
        instr_el.text = instr
        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")
        txt = OxmlElement("w:t")
        txt.text = "1"
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        run._r.append(fld_begin)
        run._r.append(instr_el)
        run._r.append(fld_sep)
        run._r.append(txt)
        run._r.append(fld_end)

    cn(fp.add_run("第 "), size=8.5, color=COLOR_MUTED)
    add_page_field(fp, " PAGE ")
    cn(fp.add_run(" 页 / 共 "), size=8.5, color=COLOR_MUTED)
    add_page_field(fp, " NUMPAGES ")
    cn(fp.add_run(" 页"), size=8.5, color=COLOR_MUTED)


def new_document(title: str, doc_kind: str) -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21.0), Cm(29.7)
    section.top_margin = Cm(2.25)
    section.bottom_margin = Cm(2.1)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.6)
    section.header_distance = Cm(1.15)
    section.footer_distance = Cm(1.05)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = FONT_EN
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = COLOR_TEXT
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(3)
    normal.paragraph_format.space_before = Pt(0)
    for style_name, size, color in (("Heading 1", 16, COLOR_PRIMARY), ("Heading 2", 13, COLOR_PRIMARY),
                                    ("Heading 3", 11.5, COLOR_TEXT), ("Title", 32, COLOR_PRIMARY)):
        st = styles[style_name]
        st.font.name = FONT_EN
        st.font.size = Pt(size)
        st.font.color.rgb = color
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT_HEAD)
    set_repeat_header_footer(section, f"智学伴 StudyMate · {doc_kind}")
    return doc


def add_cover(doc, doc_kind, subtitle, version="V2.0", date_text="2026 年 12 月", audience="学生用户、教师 / 助教与系统管理员"):
    def centered(text="", size=11, bold=False, color=COLOR_TEXT, cn_font=FONT_CN, before=0, after=0, space=None):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        if text:
            r = p.add_run(text)
            cn(r, size=size, bold=bold, color=color, cn_font=cn_font)
        return p

    centered("毕业设计 · 智学伴 StudyMate", size=11.5, color=COLOR_VIOLET, bold=True, before=18, after=40)
    p = centered("智 学 伴", size=38, bold=True, color=COLOR_PRIMARY, cn_font=FONT_HEAD, after=2)
    centered("StudyMate", size=20, bold=True, color=COLOR_VIOLET, after=16)
    p = centered(subtitle, size=14.5, bold=True, color=COLOR_TEXT, cn_font=FONT_HEAD, after=10)
    add_paragraph_border(p, "bottom", "A5B4FC", 14, 16)
    centered(doc_kind, size=29, bold=True, color=COLOR_PRIMARY, cn_font=FONT_HEAD, before=24, after=8)
    centered("RAG · 可溯源 · 可评测 · 可改进", size=11, color=COLOR_MUTED, after=36)

    # 封面信息表：无边框，标签列浅紫
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    info = [
        ("系统名称", "智学伴 StudyMate"),
        ("文档名称", doc_kind),
        ("文档版本", version),
        ("适用版本", "智学伴 v2.0 · RAG 增强版"),
        ("编制日期", date_text),
        ("读者对象", audience),
    ]
    for k, v in info:
        cells = table.add_row().cells
        cells[0].width = Cm(3.7)
        cells[1].width = Cm(10.2)
        set_cell_shading(cells[0], "EEF2FF")
        for c in cells:
            set_cell_margins(c, 95, 95, 140, 140)
        p1 = cells[0].paragraphs[0]
        cn(p1.add_run(k), size=9.5, bold=True, color=COLOR_PRIMARY, cn_font=FONT_HEAD)
        p2 = cells[1].paragraphs[0]
        cn(p2.add_run(v), size=9.5, color=COLOR_TEXT)
    centered("智学伴 · 让每一次提问都有据可查", size=10, color=COLOR_MUTED, before=16)
    centered(f"{date_text}  ·  {version}", size=10, color=COLOR_MUTED, before=24)


def add_toc(doc, entries, page_map=None, title="目　录"):
    """entries: [(display, heading_key)]；page_map: {heading_key: page}。"""
    page_map = page_map or {}
    h(doc, title, 1, new_page=True)
    para(doc, "说明：目录页码为正文实际页码；各级标题由 Word 标题样式生成，可在“视图 → 导航窗格”中快速跳转。", indent=False,
         size=9, color=COLOR_MUTED)
    for display, key in entries:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.35)
        p.paragraph_format.right_indent = Cm(0.15)
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(CONTENT_WIDTH - 0.15), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        # 二级缩进用前缀空格简单标识
        is_sub = display.startswith("    ")
        if is_sub:
            p.paragraph_format.left_indent = Cm(0.95)
        r = p.add_run(display.strip())
        cn(r, size=10.5 if not is_sub else 9.8, bold=not is_sub, color=COLOR_TEXT if not is_sub else COLOR_MUTED,
           cn_font=FONT_HEAD if not is_sub else FONT_CN)
        r2 = p.add_run("\t" + str(page_map.get(key, "—")))
        cn(r2, size=10 if not is_sub else 9.4, bold=not is_sub, color=COLOR_MUTED)


def h(doc, title: str, level: int = 1, new_page: bool = False):
    p = doc.add_paragraph(style=f"Heading {level}")
    if new_page:
        p.paragraph_format.page_break_before = True
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(15 if level == 1 else 11 if level == 2 else 8)
    p.paragraph_format.space_after = Pt(7 if level == 1 else 5 if level == 2 else 4)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(title)
    if level == 1:
        cn(r, size=16, bold=True, color=COLOR_PRIMARY, cn_font=FONT_HEAD)
        add_paragraph_border(p, "bottom", "C7D2FE", 12, 4)
    elif level == 2:
        cn(r, size=12.8, bold=True, color=COLOR_PRIMARY, cn_font=FONT_HEAD)
    else:
        cn(r, size=11.3, bold=True, color=COLOR_TEXT, cn_font=FONT_HEAD)
    return p


def para(doc, text="", indent=True, size=10.5, color=COLOR_TEXT, bold=False, align=None, before=0, after=4,
         line_spacing=1.5, cn_font=FONT_CN, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line_spacing
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    if align is not None:
        p.alignment = align
    if text:
        r = p.add_run(text)
        cn(r, size=size, bold=bold, color=color, cn_font=cn_font, italic=italic)
    return p


def rich_para(doc, parts, indent=True, size=10.5, before=0, after=4, line_spacing=1.5):
    """parts: [(text, bold)]，用于“标签：正文”的混排。"""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line_spacing
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    for text, bold in parts:
        r = p.add_run(text)
        cn(r, size=size, bold=bold, color=COLOR_TEXT)
    return p


def bullets(doc, items, size=10.2, before=1, after=1, marker="•", indent_cm=0.78):
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(indent_cm + 0.42)
        p.paragraph_format.first_line_indent = Cm(-0.42)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.38
        r = p.add_run(f"{marker} ")
        cn(r, size=size, color=COLOR_VIOLET, bold=True)
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run(lead)
            cn(r1, size=size, bold=True, color=COLOR_TEXT)
            r2 = p.add_run(rest)
            cn(r2, size=size, color=COLOR_TEXT)
        else:
            r1 = p.add_run(str(item))
            cn(r1, size=size, color=COLOR_TEXT)


def numbered(doc, items, size=10.2):
    for i, item in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.15)
        p.paragraph_format.first_line_indent = Cm(-0.5)
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.4
        r = p.add_run(f"{i}. ")
        cn(r, size=size, bold=True, color=COLOR_VIOLET)
        r2 = p.add_run(item)
        cn(r2, size=size, color=COLOR_TEXT)


def table(doc, headers, rows, widths=None, font_size=8.8, header_size=9.0, center_cols=None, row_height=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    center_cols = set(center_cols or [])
    if widths:
        total = sum(widths)
        cm_widths = [CONTENT_WIDTH * w / total for w in widths]
        for i, cm in enumerate(cm_widths):
            table.columns[i].width = Cm(cm)
    # header
    header_row = table.rows[0]
    set_repeat_header(header_row)
    set_cant_split(header_row)
    for i, text in enumerate(headers):
        cell = header_row.cells[i]
        set_cell_shading(cell, "EEF2FF")
        set_cell_margins(cell)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.2
        if i in center_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(str(text))
        cn(r, size=header_size, bold=True, color=COLOR_PRIMARY, cn_font=FONT_HEAD)
    for ridx, row in enumerate(rows):
        tr = table.add_row()
        set_cant_split(tr)
        if row_height:
            tr.height = Cm(row_height)
        for i, text in enumerate(row):
            cell = tr.cells[i]
            set_cell_margins(cell)
            if ridx % 2 == 1:
                set_cell_shading(cell, "FAFBFF")
            if widths:
                cm = CONTENT_WIDTH * widths[i] / sum(widths)
                cell.width = Cm(cm)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER if i in center_cols else WD_ALIGN_VERTICAL.TOP
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.28
            if i in center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # 支持单元格内换行
            lines = str(text).split("\n")
            for li, line in enumerate(lines):
                if li:
                    p.add_run().add_break()
                r = p.add_run(line)
                cn(r, size=font_size, color=COLOR_TEXT)
    # spacing paragraph after table
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def code(doc, text, size=8.3):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.42)
    pf.right_indent = Cm(0.15)
    pf.space_before = Pt(4)
    pf.space_after = Pt(7)
    pf.line_spacing = 1.05
    add_paragraph_shading(p, "F6F7FC", "E3E6F5")
    lines = text.strip("\n").split("\n")
    for i, line in enumerate(lines):
        run = p.add_run(line if line.strip() else " ")
        run.font.name = FONT_CODE
        run.font.size = Pt(size)
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "等线")
        run.font.color.rgb = RGBColor(0x2F, 0x35, 0x50)
        if i < len(lines) - 1:
            run.add_break()


def callout(doc, title: str, text: str, tone: str = "info"):
    """单格浅底色提示框。tone: info / warn / good。"""
    palette = {
        "info": ("EEF2FF", "C7D2FE", "3730A3"),
        "warn": ("FFF7ED", "FED7AA", "B45309"),
        "good": ("ECFDF5", "BBF7D0", "047857"),
    }
    fill, border, color = palette.get(tone, palette["info"])
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True
    set_table_borders(tbl, border, 8)
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(CONTENT_WIDTH)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, 100, 100, 160, 160)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.35
    r = p.add_run(title + "  ")
    cn(r, size=10, bold=True, color=RGBColor.from_string(color), cn_font=FONT_HEAD)
    r2 = p.add_run(text)
    cn(r2, size=9.8, color=COLOR_TEXT)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def figure(doc, image_name: str, caption: str, width_cm=15.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(str(IMAGES / image_name), width=Cm(width_cm))
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_before = Pt(0)
    cp.paragraph_format.space_after = Pt(7)
    cr = cp.add_run(caption)
    cn(cr, size=8.8, color=COLOR_MUTED, cn_font=FONT_HEAD)


def small_note(doc, text, color=COLOR_MUTED):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.35)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.35
    r = p.add_run(text)
    cn(r, size=9.0, color=color)
    return p


def load_page_map(name: str):
    path = ROOT / f"toc_pages_{name}.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}
