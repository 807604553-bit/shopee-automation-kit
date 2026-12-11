# -*- coding: utf-8 -*-
"""python-docx 排版封装：封面 / 章节 / 要点 / 表格 / 嵌图 / 金句 / 时间轴。

目的只有一个：让手册长得像一份正经资料，而不是「一堆 AI 生成的段落」。
"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "微软雅黑"
NAVY = RGBColor(0x1F, 0x3B, 0x57)
ORANGE = RGBColor(0xC4, 0x4A, 0x1F)
GREY = RGBColor(0x66, 0x66, 0x66)


class Manual:
    def __init__(self, title, subtitle="", frames_dir="frames", page_margin=2.4):
        self.doc = Document()
        self.frames_dir = frames_dir
        sec = self.doc.sections[0]
        sec.left_margin = sec.right_margin = Cm(page_margin)
        sec.top_margin = sec.bottom_margin = Cm(2.2)
        st = self.doc.styles["Normal"]
        st.font.name = FONT
        st.font.size = Pt(10.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.space_after = Pt(6)
        self._title_block(title, subtitle)

    # ---------- 基础 ----------
    def _run(self, p, text, size=10.5, bold=False, color=None):
        r = p.add_run(text)
        r.font.name = FONT
        r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        r.font.size = Pt(size)
        r.bold = bold
        if color is not None:
            r.font.color.rgb = color
        return r

    def _title_block(self, title, subtitle):
        for _ in range(2):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._run(p, title, 22, True, NAVY)
        if subtitle:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self._run(p, subtitle, 12, False, ORANGE)

    def para(self, text, size=10.5, color=None, align=None):
        p = self.doc.add_paragraph()
        if align == "c":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._run(p, text, size, False, color)
        return p

    def h1(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(8)
        self._run(p, text, 15, True, NAVY)

    def h2(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        self._run(p, text, 12, True, NAVY)

    def bullet(self, text, head=None):
        p = self.doc.add_paragraph(style="List Bullet")
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(3)
        if head:
            self._run(p, head, 10.5, True, NAVY)
        self._run(p, text, 10.5)

    def num(self, text, head=None):
        p = self.doc.add_paragraph(style="List Number")
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(3)
        if head:
            self._run(p, head, 10.5, True, NAVY)
        self._run(p, text, 10.5)

    def quote(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(8)
        self._run(p, text, 11, True, ORANGE)

    def hr(self):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(10)
        pPr = p._p.get_or_add_pPr()
        pbdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "C8D2DC")
        pbdr.append(bottom)
        pPr.append(pbdr)

    # ---------- 复合 ----------
    def img(self, fname, caption="", width_cm=8.6):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(os.path.join(self.frames_dir, fname), width=Cm(width_cm))
        if caption:
            c = self.doc.add_paragraph()
            c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            c.paragraph_format.space_after = Pt(10)
            self._run(c, caption, 8.5, False, GREY)

    def table(self, headers, rows, widths=None):
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Light Grid Accent 1"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, x in enumerate(headers):
            cell = t.rows[0].cells[i]
            cell.text = ""
            self._run(cell.paragraphs[0], x, 9, True)
        for row in rows:
            cells = t.add_row().cells
            for i, x in enumerate(row):
                cells[i].text = ""
                self._run(cells[i].paragraphs[0], str(x), 9)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def timeline(self, segs):
        """segs: [(\"00:14\", \"文本\"), ...] 逐句时间轴附录"""
        for t, s in segs:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.3
            self._run(p, t + "　", 8.5, True, ORANGE)
            self._run(p, s, 9)

    def page_break(self):
        self.doc.add_page_break()

    def save(self, path):
        self.doc.save(path)
        return os.path.getsize(path)
