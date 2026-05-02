"""
modules/report_docx.py — Word Document Report Generator (v2)
"""

import os
import re
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Twips

NAVY  = RGBColor(0x1F, 0x35, 0x64)
BLUE  = RGBColor(0x2E, 0x75, 0xB6)
GREY  = RGBColor(0x26, 0x26, 0x26)
MID   = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x1E, 0x8B, 0x4C)
RED   = RGBColor(0xC0, 0x00, 0x00)

def _cell_shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    for e in tcPr.findall(qn("w:shd")):
        tcPr.remove(e)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_fill.upper())
    tcPr.append(shd)

def _bottom_border(para, color="2E75B6", size=10):
    pPr  = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bot  = OxmlElement("w:bottom")
    bot.set(qn("w:val"),   "single")
    bot.set(qn("w:sz"),    str(size))
    bot.set(qn("w:space"), "1")
    bot.set(qn("w:color"), color.upper())
    pBdr.append(bot)
    pPr.append(pBdr)

def _add_page_numbers(doc):
    footer = doc.sections[0].footer
    para   = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    para.clear()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    def _run(text=""):
        r = para.add_run(text)
        r.font.name = "Arial"; r.font.size = Pt(9); r.font.color.rgb = MID
        return r
    def _field(r, instr):
        for ft in ("begin", "separate"):
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), ft); r._r.append(fc)
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
        it.text = f" {instr} "; r._r.append(it)
        fc2 = OxmlElement("w:fldChar"); fc2.set(qn("w:fldCharType"), "end"); r._r.append(fc2)
    _run("Page "); _field(_run(), "PAGE"); _run(" of "); _field(_run(), "NUMPAGES")

def _cover(doc, tickers, generated):
    # Navy banner via 1-cell table
    tbl  = doc.add_table(rows=1, cols=1)
    cell = tbl.rows[0].cells[0]
    _cell_shade(cell, "1F3564")
    for txt, size, bold, color in [
        ("",                    6,  False, WHITE),
        ("FinAgent",           42,  True,  WHITE),
        ("Investment Analysis Report", 20, False, RGBColor(0xBD,0xD7,0xEE)),
        ("",                    6,  False, WHITE),
    ]:
        p = cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(txt)
        r.font.name = "Arial"; r.font.size = Pt(size)
        r.font.bold = bold;    r.font.color.rgb = color

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = sub.add_run("AI-Powered Financial Data Pipeline")
    rs.font.name = "Arial"; rs.font.size = Pt(13); rs.font.color.rgb = BLUE

    rule = doc.add_paragraph()
    rule.paragraph_format.space_before = Pt(10)
    rule.paragraph_format.space_after  = Pt(10)
    _bottom_border(rule, "2E75B6", 14)

    for label, value in [
        ("Assets", "   |   ".join(tickers)),
        ("Generated", generated),
        ("Provider",  "Groq — llama-3.3-70b-versatile"),
    ]:
        mp = doc.add_paragraph()
        mp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        mp.paragraph_format.space_after = Pt(5)
        rl = mp.add_run(f"{label}:  "); rl.font.name="Arial"; rl.font.size=Pt(11); rl.font.bold=True; rl.font.color.rgb=NAVY
        rv = mp.add_run(value);         rv.font.name="Arial"; rv.font.size=Pt(11); rv.font.color.rgb=GREY

    doc.add_page_break()

def _stats_table(doc, cleaned, company_info):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(0)
    h.paragraph_format.space_after  = Pt(4)
    rh = h.add_run("Asset Summary Statistics")
    rh.font.name="Arial"; rh.font.size=Pt(17); rh.font.bold=True; rh.font.color.rgb=NAVY
    _bottom_border(h, "1F3564", 14)

    COLS = [("Ticker",0.65),("Company",1.55),("Price",0.75),("52w High",0.75),
            ("52w Low",0.75),("Period Ret",0.85),("Ann. Vol",0.75),("Sharpe",0.65),("Trend",1.05)]

    tbl = doc.add_table(rows=1, cols=len(COLS))
    tbl.style = "Table Grid"
    hrow = tbl.rows[0]
    for i, (label, w) in enumerate(COLS):
        c = hrow.cells[i]; c.width = Inches(w)
        _cell_shade(c, "1F3564")
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Twips(50); p.paragraph_format.space_after = Twips(50)
        r = p.add_run(label)
        r.font.name="Arial"; r.font.size=Pt(9); r.font.bold=True; r.font.color.rgb=WHITE

    for idx, (ticker, df) in enumerate(cleaned.items()):
        close = df["Close"].dropna(); ret = df["Daily_Return"].dropna()
        price = close.iloc[-1]; hi = close.max(); lo = close.min()
        p_ret = ((close.iloc[-1]/close.iloc[0])-1)*100
        ann_v = ret.std()*(252**0.5)*100
        sharpe = (ret.mean()/ret.std()*np.sqrt(252)) if ret.std()>0 else 0
        ma30  = df["MA_30"].iloc[-1] if "MA_30" in df.columns else None
        trend = ("↑ Above MA30" if close.iloc[-5:].mean()>ma30 else "↓ Below MA30") if (ma30 and not pd.isna(ma30)) else ""
        name  = ((company_info or {}).get(ticker,{}).get("longName") or ticker)[:24]
        vals  = [ticker, name, f"${price:.2f}", f"${hi:.2f}", f"${lo:.2f}",
                 f"{p_ret:+.2f}%", f"{ann_v:.2f}%", f"{sharpe:.2f}", trend]
        bg = "EBF3FB" if idx%2==0 else "FFFFFF"
        row = tbl.add_row()
        for j, (val, (_,w)) in enumerate(zip(vals, COLS)):
            c = row.cells[j]; c.width = Inches(w); _cell_shade(c, bg)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j==1 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before=Twips(50); p.paragraph_format.space_after=Twips(50)
            r = p.add_run(str(val)); r.font.name="Arial"; r.font.size=Pt(9)
            if j==0:   r.font.bold=True;  r.font.color.rgb=NAVY
            elif j==5: r.font.bold=True;  r.font.color.rgb=(GREEN if p_ret>=0 else RED)
            else:      r.font.color.rgb=GREY

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    doc.add_page_break()

def _inline_runs(para, text, size=Pt(11)):
    pos = 0
    for m in re.finditer(r"(\*\*(.+?)\*\*|\*(.+?)\*)", text):
        if m.start()>pos:
            r=para.add_run(text[pos:m.start()]); r.font.name="Arial"; r.font.size=size; r.font.color.rgb=GREY
        inner=m.group(2) or m.group(3); bold=m.group(0).startswith("**")
        r=para.add_run(inner); r.font.name="Arial"; r.font.size=size
        r.font.bold=bold; r.font.italic=not bold
        r.font.color.rgb=(NAVY if bold else MID)
        pos=m.end()
    if pos<len(text):
        r=para.add_run(text[pos:]); r.font.name="Arial"; r.font.size=size; r.font.color.rgb=GREY

def _h(doc, text, level):
    p = doc.add_paragraph()
    if level==1:
        p.paragraph_format.space_before=Pt(16); p.paragraph_format.space_after=Pt(3)
        r=p.add_run(text); r.font.name="Arial"; r.font.size=Pt(16); r.font.bold=True; r.font.color.rgb=NAVY
        _bottom_border(p, "2E75B6", 8)
    elif level==2:
        p.paragraph_format.space_before=Pt(10); p.paragraph_format.space_after=Pt(2)
        r=p.add_run(text); r.font.name="Arial"; r.font.size=Pt(13); r.font.bold=True; r.font.color.rgb=BLUE
    else:
        p.paragraph_format.space_before=Pt(7); p.paragraph_format.space_after=Pt(2)
        r=p.add_run(text); r.font.name="Arial"; r.font.size=Pt(11); r.font.bold=True; r.font.color.rgb=MID

def _parse(doc, md):
    blanks = 0
    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            blanks += 1
            if blanks == 1:
                sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(2)
            continue
        blanks = 0
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", line.strip()): continue
        # Headings  (# or ## → level 1),  ### → 2,  #### → 3
        if re.match(r"^#{1,2} ", line):
            _h(doc, re.sub(r"^#{1,2} ","",line).strip(), 1); continue
        if re.match(r"^### ", line):
            _h(doc, re.sub(r"^### ","",line).strip(), 2); continue
        if re.match(r"^#### ", line):
            _h(doc, re.sub(r"^#### ","",line).strip(), 3); continue
        # Bullet
        mb = re.match(r"^(\s*)[-*+] (.+)$", line)
        if mb:
            lvl = len(mb.group(1))//2
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.left_indent=Inches(0.3+0.2*lvl)
            p.paragraph_format.space_before=Pt(1); p.paragraph_format.space_after=Pt(3)
            _inline_runs(p, mb.group(2), Pt(10.5)); continue
        # Numbered
        mn = re.match(r"^\d+\. (.+)$", line)
        if mn:
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.space_after=Pt(3); p.paragraph_format.space_before=Pt(1)
            _inline_runs(p, mn.group(1), Pt(10.5)); continue
        # Body
        p = doc.add_paragraph()
        p.paragraph_format.space_before=Pt(2); p.paragraph_format.space_after=Pt(5)
        p.paragraph_format.line_spacing=Pt(14)
        _inline_runs(p, line)

def save_report_as_docx(analysis_text, tickers, cleaned,
                        company_info=None, output_dir="outputs/reports"):
    os.makedirs(output_dir, exist_ok=True)
    generated = datetime.now().strftime("%Y-%m-%d  %H:%M")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path  = os.path.join(output_dir, f"FinAgent_Report_{timestamp}.docx")

    doc = Document()
    for sec in doc.sections:
        sec.page_width=Twips(11906); sec.page_height=Twips(16838)
        sec.left_margin=Inches(1); sec.right_margin=Inches(1)
        sec.top_margin=Inches(1);  sec.bottom_margin=Inches(1)

    normal = doc.styles["Normal"]
    normal.font.name="Arial"; normal.font.size=Pt(11); normal.font.color.rgb=GREY
    normal.paragraph_format.space_after=Pt(5); normal.paragraph_format.space_before=Pt(0)

    _add_page_numbers(doc)
    _cover(doc, tickers, generated)
    _stats_table(doc, cleaned, company_info)
    _parse(doc, analysis_text)
    doc.save(out_path)
    return out_path
