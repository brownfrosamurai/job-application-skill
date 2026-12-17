#!/usr/bin/env python3
"""Build a resume or cover letter PDF from a content JSON file and the user's style.

  build_resume.py CONTENT.json STYLE.(yaml|md) OUT.pdf [--allow-shrink] [--text] [--years N] [--docx OUT.docx]

The style is the user's `Resume Style.md` note (or plain YAML). The builder keeps the style's own
font size: if the content doesn't fit `max_pages`, it exits 2 and reports the size that would fit
(FITS_AT_SMALLER) so the user can be asked first. --allow-shrink lets it go smaller (only after
they say yes). Fonts are bundled with the skill and must embed with a ToUnicode map, or it exits 3
(text a resume checker can't read). Bad content or style exits 4 with the key on stderr.

Output lines: `Pages: ...`, `ATS_RISKS: ...`, and on exit 2 `FITS_AT_SMALLER: ...` and, for a
two-column style, `SIDEBAR_OVERFLOW: ...`. A one-page style that overflows also gets
`FITS_ON_TWO_PAGES: yes|no`; a resume over one page gets `LAST_PAGE_FILL: 0.00-1.00` (how full the
last page is). With --years (their years of experience) it adds `PAGE_SUGGESTION: one-page|two-pages|none`.
Jobs listed out of date order print `DATE_ORDER: ...`. --docx also writes a Word version of the
same content (single column, no tables, contact in the body, dates on a right tab stop); Word sets
its page count, so check it in Word. --text also prints the extracted text (reading order).
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
from dataclasses import dataclass, replace
from typing import Optional
from xml.sax.saxutils import escape

from pypdf import PdfReader
from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, FrameBreak, HRFlowable, NextPageTemplate,
                                PageTemplate, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import Style, StyleError, ats_risks, load_style, page_suggestion  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "..", "assets", "fonts")
FONT_FILES = {
    "liberation-sans": ("LiberationSans", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
    "liberation-serif": ("LiberationSerif", "LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf"),
    "carlito": ("Carlito", "Carlito-Regular.ttf", "Carlito-Bold.ttf"),  # same letter widths as Calibri
}
# The font a Word file names for each style font (Word files don't embed fonts; these are on every
# computer that has Word).
WORD_FONTS = {"liberation-sans": "Arial", "liberation-serif": "Times New Roman", "carlito": "Calibri",
              "helvetica": "Arial"}
SECTION_TYPES = ("paragraph", "labeled", "entries", "lines", "list")
MIN_SIZE = 9.0


class ContentError(ValueError):
    pass


@dataclass
class BuildResult:
    pdf: bytes
    pages: int
    size: float
    margin_in: float
    text: str
    fits_at: Optional[float] = None
    sidebar_overflow: Optional[list] = None
    fits_on_two: Optional[bool] = None
    last_page_fill: Optional[float] = None


# ---------- fonts ----------

def register_fonts(font: str) -> tuple:
    if font == "helvetica":
        rl_config.canvas_basefontname = "Helvetica"
        return "Helvetica", "Helvetica-Bold"
    family, reg, bold = FONT_FILES[font]
    regular_name, bold_name = family, family + "-Bold"
    if regular_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(regular_name, os.path.join(FONT_DIR, reg)))
        pdfmetrics.registerFont(TTFont(bold_name, os.path.join(FONT_DIR, bold)))
        pdfmetrics.registerFontFamily(regular_name, normal=regular_name, bold=bold_name,
                                      italic=regular_name, boldItalic=bold_name)
    # Without this every page also declares unembedded Helvetica, which resume checkers flag.
    rl_config.canvas_basefontname = regular_name
    return regular_name, bold_name


# ---------- content validation ----------

def validate_content(content: dict) -> None:
    if not isinstance(content, dict):
        raise ContentError("content must be a JSON object")
    kind = content.get("kind")
    if kind not in ("resume", "letter"):
        raise ContentError("kind must be 'resume' or 'letter'")
    profile = content.get("profile")
    if not isinstance(profile, dict) or not str(profile.get("name", "")).strip():
        raise ContentError("profile.name is required")
    if not isinstance(profile.get("contact", []), list):
        raise ContentError("profile.contact must be a list")
    if not str(content.get("employer", "")).strip():
        raise ContentError("employer is required")
    if kind == "letter":
        paras = content.get("paragraphs")
        if not isinstance(paras, list) or not paras:
            raise ContentError("letter needs a non-empty paragraphs list")
        return
    sections = content.get("sections")
    if not isinstance(sections, list) or not sections:
        raise ContentError("resume needs a non-empty sections list")
    for i, s in enumerate(sections):
        if not isinstance(s, dict) or not s.get("id"):
            raise ContentError(f"sections[{i}].id is required")
        if s.get("type") not in SECTION_TYPES:
            raise ContentError(f"sections[{i}].type must be one of {', '.join(SECTION_TYPES)} (got {s.get('type')!r})")
        need = {"paragraph": "text", "labeled": "items", "entries": "entries", "lines": "lines", "list": "items"}[s["type"]]
        if need not in s:
            raise ContentError(f"sections[{i}] ({s['id']}) needs '{need}'")
        _check_shape(s, f"sections[{i}] ({s['id']})")


def _is_str_list(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _check_shape(s: dict, where: str) -> None:
    kind = s["type"]
    if kind == "paragraph" and not isinstance(s["text"], str):
        raise ContentError(f"{where}.text must be a string")
    if kind in ("lines", "list"):
        key = "lines" if kind == "lines" else "items"
        if not _is_str_list(s[key]):
            raise ContentError(f"{where}.{key} must be a list of strings")
    if kind == "labeled":
        if not (isinstance(s["items"], list) and all(_is_str_list(x) and len(x) == 2 for x in s["items"])):
            raise ContentError(f'{where}.items must be a list of ["Label", "values"] pairs')
    if kind == "entries":
        if not isinstance(s["entries"], list):
            raise ContentError(f"{where}.entries must be a list")
        for j, e in enumerate(s["entries"]):
            if not isinstance(e, dict):
                raise ContentError(f"{where}.entries[{j}] must be an object with org, title, location, dates, bullets")
            for k in ("org", "title", "location", "dates"):
                if e.get(k) is not None and not isinstance(e[k], str):
                    raise ContentError(f"{where}.entries[{j}].{k} must be a string")
            if not _is_str_list(e.get("bullets", [])):
                raise ContentError(f"{where}.entries[{j}].bullets must be a list of strings")


# ---------- text helpers ----------

def t(s) -> str:
    """Escape for reportlab markup; ** emphasis is dropped (no bold inside bullets or summary)."""
    return escape(str(s or "").replace("**", ""))


def join(parts, sep=" | ") -> str:
    return sep.join(p for p in parts if p)


def ascii_dates(s) -> str:
    """Date ranges with a plain spaced hyphen: strict parsers (Taleo) mis-read en and em dashes."""
    return re.sub(r"\s*[\u2012-\u2015\u2212]\s*", " - ", str(s or "")).strip()


MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def _month(word, year) -> int:
    return int(year) * 12 + MONTHS.get((word or "").lower()[:3], 1)


def _recency(dates: str):
    """(end, start) in months; "Present" ends at infinity. None when there's no year."""
    found = re.findall(r"(?:([A-Za-z]{3})[a-z]*\.?\s+)?((?:19|20)\d\d)", dates or "")
    if not found:
        return None
    start = _month(*found[0])
    end = float("inf") if re.search(r"present|current|now", dates, re.I) else _month(*found[-1])
    return (end, start)


def date_order_problems(content: dict) -> list:
    """Entries listed after one that is less recent (newest first: latest end date, then start)."""
    out = []
    for s in content.get("sections", []):
        if s.get("type") != "entries":
            continue
        prev = None
        for e in s["entries"]:
            key = _recency(e.get("dates"))
            if key is None:
                continue
            name = e.get("org") or e.get("title")
            if prev and key > prev[0]:
                out.append(f"{name} ({ascii_dates(e.get('dates'))}) is listed after "
                           f"{prev[1]} ({prev[2]}) in {s.get('title') or s['id']}")
            else:
                prev = (key, name, ascii_dates(e.get("dates")))
    return out


# ---------- styles ----------

def make_styles(pt: float, style: Style, regular: str, bold: str) -> dict:
    lead = pt * 1.18
    accent = HexColor(style.accent_color)

    def S(name, **kw):
        base = {"fontName": regular, "bulletFontName": regular, "fontSize": pt, "leading": lead}
        base.update(kw)
        return ParagraphStyle(name, **base)

    heading_kw = {"fontName": bold, "fontSize": pt + 0.5, "spaceBefore": pt * 0.5, "spaceAfter": 1}
    if style.heading_style == "small-caps":
        heading_kw["fontSize"] = pt - 0.5
    if style.heading_style == "colored":
        heading_kw["textColor"] = accent
    return {
        "name": S("name", fontName=bold, fontSize=pt + 7, leading=pt + 9, spaceAfter=pt * 0.6, alignment=TA_CENTER),
        "headline": S("headline", alignment=TA_CENTER),
        "contact": S("contact", fontSize=pt - 0.5, leading=(pt - 0.5) * 1.2, alignment=TA_CENTER),
        "h": S("h", **heading_kw),
        "body": S("body"),
        "bul": S("bul", leftIndent=12, bulletIndent=3),
        "side": S("side", wordWrap="CJK"),
        "sidebul": S("sidebul", leftIndent=10, bulletIndent=1, wordWrap="CJK"),
        "date": S("date", fontName=bold),
        "dateright": S("dateright", fontName=bold, alignment=TA_RIGHT),
        "para": S("para", spaceAfter=pt * 0.7, leading=pt * 1.35),
    }


def heading(title: str, st: dict, style: Style, width: float) -> list:
    upper = style.heading_style in ("caps-rule", "small-caps", "colored")
    out = [Paragraph(t(title.upper() if upper else title), st["h"])]
    if style.heading_style == "caps-rule":
        out.append(HRFlowable(width=width, thickness=0.6, color="black", spaceBefore=1, spaceAfter=2))
    return out


def bullet_char(style: Style) -> str:
    # base-14 Helvetica encodes "•" as code 127, which parsers read back as "(cid:127)"
    return "-" if style.font == "helvetica" else style.bullet_char


def header(content: dict, st: dict, style: Style, with_headline: bool = True) -> list:
    p = content["profile"]
    out = [Paragraph(t(p["name"]), st["name"])]
    if with_headline and p.get("headline"):
        out.append(Paragraph(t(p["headline"]), st["headline"]))
    contact = [c for c in p.get("contact", []) if c]
    portfolio = p.get("portfolio")
    if style.contact_layout == "two-line":
        line2 = portfolio or (contact.pop() if len(contact) > 1 else None)
        lines = [join(contact), line2]
    else:
        lines = [join(contact + ([portfolio] if portfolio else []))]
    out += [Paragraph(t(line), st["contact"]) for line in lines if line]
    return out


# ---------- sections ----------

def entry_flowables(e: dict, st: dict, style: Style, width: float, bchar: str) -> list:
    role = join([f"<b>{t(e.get('org'))}</b>" if e.get("org") else "", t(e.get("title")), t(e.get("location"))])
    dates = t(ascii_dates(e.get("dates")))
    bullets = [Paragraph(t(b), st["bul"], bulletText=bchar) for b in e.get("bullets", []) if b]
    if style.entry_layout == "two-line" and style.date_position != "left-column":
        # Line 1: organisation | location, dates flush right on the same baseline (extracts as one
        # line). Line 2: the title. Matches the common "company line, title line" resume layout.
        place = join([f"<b>{t(e.get('org'))}</b>" if e.get("org") else "", t(e.get("location"))])
        tbl = Table([[Paragraph(place, st["body"]), Paragraph(dates, st["dateright"])]],
                    colWidths=["72%", "28%"], hAlign="LEFT")  # % of the frame's own width
        tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                 ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        out = [tbl]
        if e.get("title"):
            out.append(Paragraph(t(e["title"]), st["body"]))
        return out + bullets
    if style.date_position == "left-column":
        inner = [Paragraph(role, st["body"])] + bullets
        tbl = Table([[Paragraph(dates, st["date"]), inner]], colWidths=[width * 0.18, width * 0.82])
        tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                 ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 1),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
        return [tbl]
    if style.date_position == "own-line":
        out = [Paragraph(role, st["body"])]
        if dates:
            out.append(Paragraph(dates, st["date"]))
        return out + bullets
    # inline-right: dates inline on the role line; a right-aligned date column extracts out of
    # order and parsers attach dates to the wrong role.
    line = join([role, f"<b>{dates}</b>" if dates else ""])
    return [Paragraph(line, st["body"])] + bullets


def section_flowables(s: dict, st: dict, style: Style, width: float, narrow: bool = False) -> list:
    is_skills = s["type"] == "labeled" and s["id"] == "skills"
    if is_skills and style.skills_layout == "none":
        return []
    body = st["side"] if narrow else st["body"]
    bul = st["sidebul"] if narrow else st["bul"]
    bchar = bullet_char(style)
    out = heading(s.get("title") or s["id"].title(), st, style, width)
    if s["type"] == "paragraph":
        out.append(Paragraph(t(s["text"]), body))
    elif s["type"] == "labeled":
        if is_skills and style.skills_layout == "comma-list":
            out.append(Paragraph(t(", ".join(v for _, v in s["items"])), body))
        else:
            out += [Paragraph(f"<b>{t(k)}:</b> {t(v)}", body) for k, v in s["items"]]
    elif s["type"] == "entries":
        for e in s["entries"]:
            out += entry_flowables(e, st, style, width, bchar)
    elif s["type"] == "lines":
        out += [Paragraph(t(x), body) for x in s["lines"] if x]
    elif s["type"] == "list":
        out += [Paragraph(t(x), bul, bulletText=bchar) for x in s["items"] if x]
    return out


def ordered_sections(content: dict, style: Style) -> list:
    secs = [s for s in content["sections"] if not (s["id"] == "summary" and not style.show_summary)]
    rank = {sid: i for i, sid in enumerate(style.section_order)}
    return sorted(secs, key=lambda s: (rank.get(s["id"], len(rank)), content["sections"].index(s)))


# ---------- rendering ----------

def page_size(style: Style):
    return A4 if style.page_size == "a4" else LETTER


def render(content: dict, style: Style, size: float, margin_in: float) -> bytes:
    regular, bold = register_fonts(style.font)
    buf = io.BytesIO()
    name = content["profile"]["name"]
    meta = {"title": f"{name} - {content.get('employer', '')}", "author": name}
    if content["kind"] == "letter":
        st = make_styles(11, style, regular, bold)
        doc = SimpleDocTemplate(buf, pagesize=page_size(style), leftMargin=inch, rightMargin=inch,
                                topMargin=inch, bottomMargin=inch, **meta)
        story = header(content, st, style, with_headline=False) + [Spacer(1, 16)]
        for p in [content.get("date", ""), content.get("salutation") or f"Dear {content['employer']} Hiring Team,"] + content["paragraphs"]:
            if p:
                story.append(Paragraph(t(p), st["para"]))
        story.append(Paragraph(t(content.get("closing") or "Sincerely,") + "<br/>" + t(name), st["para"]))
        doc.build(story)
        return buf.getvalue()

    st = make_styles(size, style, regular, bold)
    m = margin_in * inch
    if style.columns == 2:
        return render_two_columns(content, style, st, m, buf, meta)
    doc = SimpleDocTemplate(buf, pagesize=page_size(style), leftMargin=m, rightMargin=m, topMargin=m,
                            bottomMargin=m, **meta)
    story = header(content, st, style)
    for s in ordered_sections(content, style):
        story += section_flowables(s, st, style, doc.width)
    doc.build(story)
    return buf.getvalue()


GAP = 14  # points between sidebar and main column


def _height(flowables: list, width: float) -> float:
    total = 0.0
    for f in flowables:
        total += f.wrap(width, 10_000)[1] + f.getSpaceBefore() + f.getSpaceAfter()
    return total


def _two_col_geometry(content: dict, style: Style, st: dict, m: float):
    pw, ph = page_size(style)
    width, height = pw - 2 * m, ph - 2 * m
    head = header(content, st, style)
    head_h = _height(head, width) + 4
    side_w = width * style.sidebar_width - GAP / 2
    main_w = width - side_w - GAP
    side_x = m if style.sidebar_side == "left" else m + main_w + GAP
    main_x = m + side_w + GAP if style.sidebar_side == "left" else m
    body_h = height - head_h
    return head, head_h, side_w, main_w, side_x, main_x, body_h, width


def _split_sections(content: dict, style: Style):
    secs = ordered_sections(content, style)
    side = [s for s in secs if s["id"] in style.sidebar_sections]
    main = [s for s in secs if s["id"] not in style.sidebar_sections]
    return side, main


def render_two_columns(content, style, st, m, buf, meta) -> bytes:
    pw, ph = page_size(style)
    head, head_h, side_w, main_w, side_x, main_x, body_h, width = _two_col_geometry(content, style, st, m)
    side, main = _split_sections(content, style)
    pad = dict(leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    f_head = Frame(m, ph - m - head_h, width, head_h, id="head", **pad)
    f_side = Frame(side_x, m, side_w, body_h, id="side", **pad)
    f_main = Frame(main_x, m, main_w, body_h, id="main", **pad)
    f_later = Frame(m, m, width, ph - 2 * m, id="later", **pad)
    accent = HexColor(style.accent_color)
    rule_x = (side_x + side_w + GAP / 2) if style.sidebar_side == "left" else (main_x + main_w + GAP / 2)

    def first_page(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(accent)
        canvas.setLineWidth(0.5)
        canvas.line(rule_x, m, rule_x, m + body_h - 2)
        canvas.restoreState()

    doc = BaseDocTemplate(buf, pagesize=(pw, ph), leftMargin=m, rightMargin=m, topMargin=m, bottomMargin=m, **meta)
    doc.addPageTemplates([PageTemplate(id="first", frames=[f_head, f_side, f_main], onPage=first_page),
                          PageTemplate(id="later", frames=[f_later])])
    story = head + [NextPageTemplate("later"), FrameBreak()]
    for s in side:
        story += section_flowables(s, st, style, side_w, narrow=True)
    story.append(FrameBreak())
    for s in main:
        story += section_flowables(s, st, style, main_w)
    doc.build(story)
    return buf.getvalue()


def sidebar_overflow(content: dict, style: Style, size: float, margin_in: float) -> list:
    """Sidebar sections that don't fit the page-1 sidebar (they would spill into the main column)."""
    if content["kind"] != "resume" or style.columns != 2:
        return []
    regular, bold = register_fonts(style.font)
    st = make_styles(size, style, regular, bold)
    _, _, side_w, _, _, _, body_h, _ = _two_col_geometry(content, style, st, margin_in * inch)
    side, _ = _split_sections(content, style)
    used, over = 0.0, []
    for s in side:
        used += _height(section_flowables(s, st, style, side_w, narrow=True), side_w)
        if used > body_h:
            over.append(s["id"])
    return over


def pdf_pages(pdf: bytes) -> int:
    return len(PdfReader(io.BytesIO(pdf)).pages)


def pdf_text(pdf: bytes) -> str:
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)


def build(content: dict, style: Style, allow_shrink: bool = False) -> BuildResult:
    validate_content(content)
    if content["kind"] == "letter":
        pdf = render(content, style, 11, 1.0)
        return BuildResult(pdf, pdf_pages(pdf), 11, 1.0, pdf_text(pdf))
    tries = [(style.size_body, 0.6), (style.size_body, 0.5)]
    smaller = []
    s = style.size_body - 0.25
    while s >= MIN_SIZE - 1e-9:
        smaller.append((round(s, 2), 0.5))
        s -= 0.25
    smaller.append((MIN_SIZE, 0.45))
    if allow_shrink:
        tries += smaller
    pdf, size, margin = b"", style.size_body, 0.6
    for size, margin in tries:
        if sidebar_overflow(content, style, size, margin):
            continue
        pdf = render(content, style, size, margin)
        if pdf_pages(pdf) <= style.max_pages:
            return BuildResult(pdf, pdf_pages(pdf), size, margin, pdf_text(pdf), last_page_fill=last_page_fill(pdf))
    # Didn't fit: report the original size, and the largest smaller size that would fit.
    size, margin = style.size_body, 0.5
    over = sidebar_overflow(content, style, size, margin)
    pdf = render(content, style, size, margin) if not over else render_ignoring_overflow(content, style, size, margin)
    fits_at = None
    if not allow_shrink:
        for s2, m2 in smaller:
            if not sidebar_overflow(content, style, s2, m2) and pdf_pages(render(content, style, s2, m2)) <= style.max_pages:
                fits_at = s2
                break
    fits_on_two = None
    if style.max_pages == 1:
        two = replace(style, max_pages=2)
        fits_on_two = any(not sidebar_overflow(content, two, s2, m2) and pdf_pages(render(content, two, s2, m2)) <= 2
                          for s2, m2 in [(style.size_body, 0.6), (style.size_body, 0.5)])
    return BuildResult(pdf, pdf_pages(pdf), size, margin, pdf_text(pdf), fits_at, over or None, fits_on_two)


def last_page_fill(pdf: bytes) -> Optional[float]:
    """How full the last page is (0-1), measured from the lowest text on it; None for one page."""
    reader = PdfReader(io.BytesIO(pdf))
    if len(reader.pages) < 2:
        return None
    page = reader.pages[-1]
    height = float(page.mediabox.height)
    ys = []
    page.extract_text(visitor_text=lambda text, cm, tm, *_: ys.append(cm[5] + tm[5]) if text.strip() else None)
    if not ys:
        return 0.0
    first = reader.pages[0]
    top_ys = []
    first.extract_text(visitor_text=lambda text, cm, tm, *_: top_ys.append(cm[5] + tm[5]) if text.strip() else None)
    full = max(top_ys) - min(top_ys)  # the first page is full, so its text span is the usable height
    return round(min(1.0, max(0.0, (max(ys) - min(ys)) / full)), 2) if full > 0 else 1.0


def render_ignoring_overflow(content, style, size, margin) -> bytes:
    return render(content, style, size, margin)


# ---------- Word output ----------

def write_docx(content: dict, style: Style, out: str, size: float, margin_in: float) -> None:
    """A Word version of the same content: one column, no tables or text boxes, contact details in
    the body (not the page header), dates on a right tab stop, the style's font, size and colours."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    letter = content["kind"] == "letter"
    size = 11 if letter else size
    margin = 1.0 if letter else margin_in
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = (Inches(8.5), Inches(11)) if style.page_size == "letter" else (Inches(8.27), Inches(11.69))
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(margin)
    text_w = sec.page_width - sec.left_margin - sec.right_margin
    font = WORD_FONTS[style.font]
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = font, Pt(size)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), font)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0
    accent = RGBColor.from_string(style.accent_color.lstrip("#").upper())

    def para(text="", bold=False, pt=None, align=None, color=None, after=0, style_name=None):
        p = doc.add_paragraph(style=style_name) if style_name else doc.add_paragraph()
        p.paragraph_format.space_after = Pt(after)
        if align:
            p.alignment = align
        if text:
            r = p.add_run(text)
            r.bold, r.font.size = bold, Pt(pt or size)
            if color is not None:
                r.font.color.rgb = color
        return p

    def run(p, text, bold=False):
        r = p.add_run(text)
        r.bold, r.font.size = bold, Pt(size)
        return r

    def clean(s):
        return str(s or "").replace("**", "")

    prof = content["profile"]
    para(prof["name"], bold=True, pt=size + 7, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    if not letter and prof.get("headline"):
        para(clean(prof["headline"]), align=WD_ALIGN_PARAGRAPH.CENTER)
    contact = [c for c in prof.get("contact", []) if c]
    portfolio = prof.get("portfolio")
    if style.contact_layout == "two-line":
        line2 = portfolio or (contact.pop() if len(contact) > 1 else None)
        lines = [join(contact), line2]
    else:
        lines = [join(contact + ([portfolio] if portfolio else []))]
    for line in [l for l in lines if l]:
        para(line, pt=size - 0.5, align=WD_ALIGN_PARAGRAPH.CENTER)

    if letter:
        para(after=size)
        for p in [content.get("date", ""), content.get("salutation") or f"Dear {content['employer']} Hiring Team,"] + content["paragraphs"]:
            if p:
                para(clean(p), after=size * 0.7)
        para(clean(content.get("closing") or "Sincerely,"))
        para(prof["name"])
        doc.save(out)
        return

    def heading_par(title):
        upper = style.heading_style in ("caps-rule", "small-caps", "colored")
        p = para(title.upper() if upper else title, bold=True, pt=size + 0.5,
                 color=accent if style.heading_style == "colored" else None)
        p.paragraph_format.space_before = Pt(size * 0.6)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.keep_with_next = True
        if style.heading_style == "caps-rule":  # a paragraph border, not a drawn line or table
            pbdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            for k, v in (("w:val", "single"), ("w:sz", "4"), ("w:space", "1"), ("w:color", "000000")):
                bottom.set(qn(k), v)
            pbdr.append(bottom)
            p._p.get_or_add_pPr().append(pbdr)

    def bullet(text):
        p = doc.add_paragraph(clean(text), style="List Bullet")
        p.paragraph_format.space_after = Pt(0)
        for r in p.runs:
            r.font.size = Pt(size)

    for s in ordered_sections(content, style):
        is_skills = s["type"] == "labeled" and s["id"] == "skills"
        if is_skills and style.skills_layout == "none":
            continue
        heading_par(s.get("title") or s["id"].title())
        if s["type"] == "paragraph":
            para(clean(s["text"]))
        elif s["type"] == "labeled":
            if is_skills and style.skills_layout == "comma-list":
                para(", ".join(v for _, v in s["items"]))
            else:
                for k, v in s["items"]:
                    p = para()
                    run(p, f"{k}: ", bold=True)
                    run(p, clean(v))
        elif s["type"] == "entries":
            for e in s["entries"]:
                dates = ascii_dates(e.get("dates"))
                p = para()
                p.paragraph_format.keep_with_next = True
                if style.entry_layout == "two-line":
                    p.paragraph_format.tab_stops.add_tab_stop(text_w, WD_TAB_ALIGNMENT.RIGHT)
                    if e.get("org"):
                        run(p, e["org"], bold=True)
                    if e.get("location"):
                        run(p, (" | " if e.get("org") else "") + e["location"])
                    if dates:
                        run(p, "\t")
                        run(p, dates, bold=True)
                    if e.get("title"):
                        para(e["title"]).paragraph_format.keep_with_next = True
                else:
                    if e.get("org"):
                        run(p, e["org"], bold=True)
                    rest = join([e.get("title"), e.get("location")])
                    if rest:
                        run(p, (" | " if e.get("org") else "") + rest)
                    if dates and style.date_position == "own-line":
                        para(dates, bold=True)
                    elif dates:
                        run(p, " | ")
                        run(p, dates, bold=True)
                for b in e.get("bullets", []):
                    if b:
                        bullet(b)
        elif s["type"] == "lines":
            for x in s["lines"]:
                if x:
                    para(clean(x))
        elif s["type"] == "list":
            for x in s["items"]:
                if x:
                    bullet(x)
    doc.core_properties.author = prof["name"]
    doc.core_properties.title = f"{prof['name']} - {content.get('employer', '')}"
    doc.save(out)


# ---------- checks ----------

def ats_font_problems(pdf: bytes) -> list:
    """Fonts a resume parser can't map back to text: not embedded, or no ToUnicode map."""
    bad = []
    for page in PdfReader(io.BytesIO(pdf)).pages:
        for f in page["/Resources"]["/Font"].values():
            f = f.get_object()
            base = str(f["/BaseFont"])
            if base in ("/Helvetica", "/Helvetica-Bold"):
                continue  # standard font every PDF reader knows; text maps through its standard encoding
            d = f.get("/FontDescriptor")
            embedded = d is not None and any(k in d.get_object() for k in ("/FontFile", "/FontFile2", "/FontFile3"))
            if not embedded or "/ToUnicode" not in f:
                bad.append(base)
    return sorted(set(bad))


# ---------- CLI ----------

def main(argv: list) -> int:
    flags = {a for a in argv if a.startswith("--")}
    args = [a for a in argv if not a.startswith("--")]
    docx_out = None
    if "--docx" in argv:
        i = argv.index("--docx")
        if i + 1 >= len(argv) or not argv[i + 1].lower().endswith(".docx"):
            print("INPUT ERROR: --docx needs an output path ending in .docx", file=sys.stderr)
            return 4
        docx_out = argv[i + 1]
        argv = argv[:i] + ["--docx"] + argv[i + 2:]
        flags = {a for a in argv if a.startswith("--")}
        args = [a for a in argv if not a.startswith("--")]
    years = None
    if "--years" in argv:
        i = argv.index("--years")
        try:
            years = float(argv[i + 1])
        except (IndexError, ValueError):
            print("INPUT ERROR: --years needs a number, e.g. --years 7.5", file=sys.stderr)
            return 4
        args = [a for j, a in enumerate(argv) if not a.startswith("--") and j != i + 1]
    if len(args) != 3 or flags - {"--allow-shrink", "--text", "--years", "--docx"}:
        print(__doc__, file=sys.stderr)
        return 4
    content_path, style_path, out = args
    try:
        with open(content_path, encoding="utf-8") as fh:
            content = json.load(fh)
        with open(style_path, encoding="utf-8") as fh:
            style = load_style(fh.read())
        result = build(content, style, allow_shrink="--allow-shrink" in flags)
    except json.JSONDecodeError as e:
        print(f"CONTENT ERROR: content JSON could not be read: {e}", file=sys.stderr)
        return 4
    except (ContentError, StyleError) as e:
        print(f"{'STYLE' if isinstance(e, StyleError) else 'CONTENT'} ERROR: {e}", file=sys.stderr)
        return 4
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(result.pdf)
    words = len(result.text.split())
    print(f"Pages: {result.pages} | body {result.size}pt | margin {result.margin_in}in | words {words} | {out}")
    print(f"ATS_RISKS: {', '.join(ats_risks(style)) or 'none'}")
    code = 0
    limit = 1 if content["kind"] == "letter" else style.max_pages
    if result.pages > limit or result.sidebar_overflow:
        print(f"FITS_AT_SMALLER: {result.fits_at if result.fits_at else 'none'}")
        if result.sidebar_overflow:
            print(f"SIDEBAR_OVERFLOW: {', '.join(result.sidebar_overflow)}")
        if result.fits_on_two is not None:
            print(f"FITS_ON_TWO_PAGES: {'yes' if result.fits_on_two else 'no'}")
        print("OVERFLOW: does not fit at the style's size. Cut per references/build.md, or offer the smaller size.")
        code = 2
    else:
        bad = ats_font_problems(result.pdf)
        if bad:
            print(f"ATS FONT PROBLEM: {', '.join(bad)} not embedded with a ToUnicode map. Do not send this PDF.")
            code = 3
    for problem in date_order_problems(content):
        print(f"DATE_ORDER: {problem}")
    if docx_out:
        write_docx(content, style, docx_out, result.size, result.margin_in)
        print(f"DOCX: {docx_out} (same content; Word sets the page count, so open it to check)")
    if result.last_page_fill is not None:
        print(f"LAST_PAGE_FILL: {result.last_page_fill:.2f}")
    if years is not None and content["kind"] == "resume":
        print(f"PAGE_SUGGESTION: {page_suggestion(years, style.max_pages, result.fits_on_two) or 'none'}")
    if "--text" in flags:
        print("---- extracted text (reading order) ----")
        print(result.text)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
