#!/usr/bin/env python3
"""Read an attached resume (.pdf or .docx) and report its text plus layout FACTS as JSON.

  inspect_resume.py RESUME.(pdf|docx)
  inspect_resume.py --versions      (Python and library versions, for checking the sandbox)

The script reports what it sees; Claude decides the style from these facts (references/styles.md)
and the user confirms a short summary. Facts: readable/reason, text, page_size, pages, fonts
(by share of characters, with serif/sans family), body_size, colors (non-black text), heading_lines,
column_hint, date_hint, entry_hint. An unreadable file (scan, text boxes, corrupt) returns readable=false with a
reason and exit 0. An unsupported file type exits 4.
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Optional

SERIF_HINTS = ("times", "georgia", "garamond", "cambria", "serif", "book", "minion", "caslon",
               "baskerville", "palatino", "didot", "bodoni", "merriweather", "playfair")
YEAR = re.compile(r"(?<!\d)(19|20)\d\d(?!\d)")


@dataclass
class Facts:
    readable: bool = True
    reason: str = ""
    text: str = ""
    page_size: str = "other"
    pages: int = 0
    fonts: list = field(default_factory=list)
    body_size: Optional[float] = None
    colors: list = field(default_factory=list)
    heading_lines: list = field(default_factory=list)
    column_hint: dict = field(default_factory=lambda: {"columns": 1, "split_x": None, "side_of_narrow": None})
    date_hint: str = "unknown"
    entry_hint: str = "unknown"  # one-line | two-line (title on its own line under the company line)


def family_of(font_name: str) -> str:
    n = (font_name or "").lower()
    if "sans" in n:
        return "sans"
    return "serif" if any(h in n for h in SERIF_HINTS) else "sans"


def clean_font(name: str) -> str:
    name = re.sub(r"^[A-Z]{6}\+", "", name or "")  # subset prefix
    return re.sub(r"[-,](Bold|Italic|Regular|BoldItalic|Oblique|BoldOblique|Roman|Medium|Light|Semibold|SemiBold)\b.*$", "", name)


def round_q(x: float) -> float:
    return round(x * 4) / 4


def page_size_name(w_in: float, h_in: float) -> str:
    w, h = sorted((w_in, h_in))
    if abs(w - 8.5) < 0.06 and abs(h - 11) < 0.06:
        return "letter"
    if abs(w - 8.27) < 0.06 and abs(h - 11.69) < 0.06:
        return "a4"
    return "other"


def font_shares(counter: Counter) -> list:
    total = sum(counter.values()) or 1
    return [{"name": n, "family": family_of(n), "share": round(c / total, 3)} for n, c in counter.most_common()]


def date_hint_from_lines(lines: list) -> str:
    votes = Counter()
    for line in lines:
        text = line.strip()
        if not YEAR.search(text):
            continue
        words = text.split()
        first_year = YEAR.search(text)
        if len(words) <= 4 and all(YEAR.search(w) or not re.search(r"[A-Za-z]{4,}", w) or w.lower() in ("present", "current", "now") for w in words):
            votes["own-line"] += 1
        elif first_year.start() <= 2 and re.search(r"[A-Za-z]{3,}", text[first_year.end():]):
            votes["left-column"] += 1
        elif first_year.start() > len(text) * 0.5:
            votes["inline-right"] += 1
    if not votes:
        return "unknown"
    kind, n = votes.most_common(1)[0]
    return kind if n >= 2 else "unknown"


def entry_hint_from_lines(lines: list) -> str:
    """two-line when job lines end in dates and the next line is a short, dateless title."""
    lines = [l.strip() for l in lines if l.strip()]
    ending, two = 0, 0
    for i, text in enumerate(lines[:-1]):
        first_year = YEAR.search(text)
        if not first_year or first_year.start() <= len(text) * 0.5:
            continue
        ending += 1
        nxt = lines[i + 1]
        if (not YEAR.search(nxt) and len(nxt.split()) <= 8 and not nxt[0] in "•-–*·▪●"
                and not (nxt.isupper() and any(c.isalpha() for c in nxt))):
            two += 1
    if two >= 2 and two >= ending / 2:
        return "two-line"
    return "one-line" if ending >= 2 else "unknown"


def is_heading(text: str, size: float, bold: bool, body: Optional[float], styled: bool = False) -> bool:
    words = text.split()
    if not words or len(words) > 4 or YEAR.search(text) or "@" in text:
        return False
    caps = text.isupper() and any(c.isalpha() for c in text)
    bigger = body is not None and size is not None and size > body + 0.5
    return styled or bold or caps or bigger


# ---------- PDF ----------

def _hex(color) -> Optional[str]:
    if color is None:
        return None
    if isinstance(color, (int, float)):
        color = (color,)
    c = list(color)
    if len(c) == 1:
        return None  # grayscale: treat as black/grey text
    if len(c) == 4:  # CMYK
        k = c[3]
        c = [(1 - c[0]) * (1 - k), (1 - c[1]) * (1 - k), (1 - c[2]) * (1 - k)]
    if len(c) != 3:
        return None
    r, g, b = (max(0, min(255, round(v * 255))) for v in c)
    if max(r, g, b) < 40:
        return None  # black / near black
    return f"#{r:02X}{g:02X}{b:02X}"


# Limits for files from anywhere (a "make it look like this" sample may be a downloaded template):
# a resume never needs more, and they keep a hostile file from exhausting memory or time.
MAX_PDF_PAGES = 10
MAX_DOCX_UNPACKED = 50 * 1024 * 1024
MAX_DOCX_PART = 20 * 1024 * 1024
UNREADABLE = "the file is damaged or in a form I can't read"


def docx_too_large(path: str) -> Optional[str]:
    """A reason to refuse a .docx whose unpacked size is suspicious (a "zip bomb"), else None."""
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
    except Exception:
        return None  # not a zip: python-docx reports it as unreadable
    if sum(i.file_size for i in infos) > MAX_DOCX_UNPACKED or any(i.file_size > MAX_DOCX_PART for i in infos):
        return "the file is too large to read safely (over 50 MB once unpacked)"
    return None


def inspect_pdf(path: str) -> Facts:
    try:
        return _inspect_pdf(path)
    except Exception:
        return Facts(readable=False, reason=UNREADABLE)


def _inspect_pdf(path: str) -> Facts:
    import pdfplumber
    facts = Facts()
    try:
        doc = pdfplumber.open(path)
    except Exception:
        return Facts(readable=False, reason="file could not be opened")
    with doc:
        facts.pages = len(doc.pages)
        if not doc.pages:
            return Facts(readable=False, reason="file could not be opened")
        first = doc.pages[0]
        facts.page_size = page_size_name(float(first.width) / 72, float(first.height) / 72)
        fonts, sizes, colors = Counter(), Counter(), Counter()
        texts, heads, line_texts = [], [], []
        for page in doc.pages[:MAX_PDF_PAGES]:
            for ch in page.chars:
                if not ch["text"].strip():
                    continue
                fonts[clean_font(ch.get("fontname", ""))] += 1
                sizes[round_q(float(ch.get("size", 0)))] += 1
                hx = _hex(ch.get("non_stroking_color"))
                if hx:
                    colors[hx] += 1
            for region, side in page_regions(page):
                texts.append(region.extract_text() or "")
                for ln in region.extract_text_lines(return_chars=True):
                    line_texts.append(ln["text"])
                    if page is first:
                        heads.append((ln, side))
        facts.text = "\n".join(t for t in texts if t).strip()
        if not facts.text:
            return Facts(readable=False, reason="no selectable text (scanned or image-only)",
                         pages=facts.pages, page_size=facts.page_size)
        facts.fonts = font_shares(fonts)
        facts.body_size = sizes.most_common(1)[0][0] if sizes else None
        facts.colors = [c for c, _ in colors.most_common()]
        found = []
        for ln, side in heads:
            chars = [c for c in ln["chars"] if c["text"].strip()]
            if not chars:
                continue
            size = max(float(c["size"]) for c in chars)
            bold = sum("bold" in c.get("fontname", "").lower() for c in chars) > len(chars) / 2
            if is_heading(ln["text"], size, bold, facts.body_size):
                found.append({"text": ln["text"].strip(), "size": round_q(size), "bold": bold,
                              "caps": ln["text"].isupper(), "color": _hex(chars[0].get("non_stroking_color")),
                              "x0": round(float(ln["x0"]), 1), "side": side})
        facts.heading_lines = found
        facts.column_hint = pdf_columns(first)
        facts.date_hint = date_hint_from_lines(line_texts)
        facts.entry_hint = entry_hint_from_lines(line_texts)
    return facts


def page_regions(page) -> list:
    """(region, side) pieces of a page in reading order: a full-width header, then each column.

    Two-column pages are split at the gutter so the text of the two columns never interleaves.
    The header is every line near the top that crosses the gutter (name and contact blocks
    usually do); a layout with the name inside the sidebar has no header region.
    """
    W, H = float(page.width), float(page.height)
    gutter = pdf_gutter(page)
    if not gutter:
        return [(page, "full")]
    lo, hi = gutter
    mid = (lo + hi) / 2
    lo, hi = lo + 2, hi - 2  # column text may touch the gutter's edges; header lines cross its middle
    header_bottom = 0.0
    for ln in page.extract_text_lines(return_chars=True):
        if float(ln["top"]) > H * 0.25:
            break
        if any(lo <= float(c["x0"]) <= hi or lo <= float(c["x1"]) <= hi or (float(c["x0"]) < lo and float(c["x1"]) > hi)
               for c in ln["chars"]):
            header_bottom = max(header_bottom, float(ln["bottom"]))
    regions = []
    if header_bottom > 0:
        regions.append((page.within_bbox((0, 0, W, header_bottom + 0.5)), "full"))
    regions.append((page.within_bbox((0, header_bottom + 0.5, mid, H)), "left"))
    regions.append((page.within_bbox((mid, header_bottom + 0.5, W, H)), "right"))
    return regions


def pdf_columns(page) -> dict:
    W = float(page.width)
    gutter = pdf_gutter(page)
    if not gutter:
        return {"columns": 1, "split_x": None, "side_of_narrow": None}
    split = (gutter[0] + gutter[1]) / 2
    return {"columns": 2, "split_x": round(split, 1), "side_of_narrow": "left" if split < W / 2 else "right"}


def pdf_gutter(page):
    """The empty vertical band between two columns, as (x_left, x_right), or None."""
    W, H = float(page.width), float(page.height)
    words = [w for w in page.extract_words() if float(w["top"]) > H * 0.18]
    if len(words) < 20:
        return None
    covered = [False] * (int(W) + 1)
    for w in words:
        for x in range(int(w["x0"]), min(int(w["x1"]) + 1, len(covered))):
            covered[x] = True
    lo, hi, need = int(W * 0.15), int(W * 0.85), W * 0.015  # ~9pt: tight gutters exist
    best, run_start = None, None
    for x in range(lo, hi + 1):
        if not covered[x]:
            run_start = x if run_start is None else run_start
            if x - run_start + 1 >= need and (best is None or x - run_start > best[1] - best[0]):
                best = (run_start, x)
        else:
            run_start = None
    if not best:
        return None
    split = (best[0] + best[1]) / 2
    left = sum(1 for w in words if w["x1"] <= split)
    right = sum(1 for w in words if w["x0"] >= split)
    if min(left, right) < len(words) * 0.15:
        return None
    return (float(best[0]), float(best[1] + 1))


# ---------- DOCX ----------

def _word_saved_pages(path: str, words: int):
    """The page count Word saved in docProps/app.xml, trusted only when Word's saved word count
    matches the text (within 15%): templates and other apps leave stale placeholder values."""
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            if z.getinfo("docProps/app.xml").file_size > 1024 * 1024:
                return None
            app = z.read("docProps/app.xml").decode("utf-8", "replace")
    except Exception:
        return None
    pages, saved = re.search(r"<Pages>(\d+)</Pages>", app), re.search(r"<Words>(\d+)</Words>", app)
    if not (pages and saved and words) or int(pages.group(1)) < 1:
        return None
    return int(pages.group(1)) if abs(int(saved.group(1)) - words) <= words * 0.15 else None


def inspect_docx(path: str) -> Facts:
    reason = docx_too_large(path)
    if reason:
        return Facts(readable=False, reason=reason)
    try:
        return _inspect_docx(path)
    except Exception:
        return Facts(readable=False, reason=UNREADABLE)


def _inspect_docx(path: str) -> Facts:
    try:
        from docx import Document
        doc = Document(path)
    except Exception:
        return Facts(readable=False, reason="file could not be opened")
    facts = Facts(pages=None)  # Word files have no fixed page count until rendered; see _word_saved_pages
    sec = doc.sections[0]
    if sec.page_width and sec.page_height:
        facts.page_size = page_size_name(sec.page_width.inches, sec.page_height.inches)
    normal = doc.styles["Normal"].font
    default_font = normal.name or "Calibri"
    default_size = normal.size.pt if normal.size else 11.0

    paragraphs = list(doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                paragraphs += cell.paragraphs
    header_paras = []
    for section in doc.sections:
        for part in (section.header, section.footer):
            try:
                header_paras += [p for p in part.paragraphs if p.text.strip()]
            except Exception:
                pass
    paragraphs = header_paras + paragraphs
    texts = []
    seen_cells = set()
    for p in paragraphs:
        key = id(p._p)
        if p.text.strip() and key not in seen_cells:  # merged cells repeat the same paragraph
            seen_cells.add(key)
            texts.append(p.text)
    facts.text = "\n".join(texts)
    facts.pages = _word_saved_pages(path, len(facts.text.split()))
    xml = doc.element.xml
    if len(facts.text.split()) < 50 and "txbxContent" in xml:
        return Facts(readable=False, reason="text is inside text boxes", page_size=facts.page_size)
    if not facts.text.strip():
        return Facts(readable=False, reason="no text found", page_size=facts.page_size)

    fonts, sizes, colors = Counter(), Counter(), Counter()
    heads = []
    for p in paragraphs:
        runs = [r for r in p.runs if r.text.strip()]
        for r in runs:
            n = len(r.text.strip())
            fonts[r.font.name or (p.style.font.name if p.style is not None and p.style.font.name else default_font)] += n
            sizes[round_q(r.font.size.pt if r.font.size else default_size)] += n
            rgb = r.font.color.rgb if r.font.color is not None and r.font.color.type is not None else None
            if rgb is not None and str(rgb) != "000000":
                colors[f"#{rgb}"] += n
    facts.fonts = font_shares(fonts)
    facts.body_size = sizes.most_common(1)[0][0] if sizes else default_size
    facts.colors = [c for c, _ in colors.most_common()]
    for p in paragraphs:
        runs = [r for r in p.runs if r.text.strip()]
        if not runs:
            continue
        size = max((r.font.size.pt if r.font.size else default_size) for r in runs)
        bold = any(r.bold for r in runs)
        styled = p.style is not None and p.style.name.lower().startswith(("heading", "title"))
        if is_heading(p.text.strip(), size, bold, facts.body_size, styled):
            rgb = runs[0].font.color.rgb if runs[0].font.color is not None and runs[0].font.color.type is not None else None
            heads.append({"text": p.text.strip(), "size": round_q(size), "bold": bold, "caps": p.text.isupper(),
                          "color": f"#{rgb}" if rgb is not None and str(rgb) != "000000" else None})
    facts.heading_lines = heads
    facts.column_hint = docx_columns(doc, sec)
    facts.date_hint = date_hint_from_lines(texts)
    facts.entry_hint = entry_hint_from_lines(texts)
    return facts


def docx_columns(doc, sec) -> dict:
    single = {"columns": 1, "split_x": None, "side_of_narrow": None}
    try:
        text_w = (sec.page_width - sec.left_margin - sec.right_margin).inches
    except Exception:
        text_w = None
    body_words = sum(len(p.text.split()) for p in doc.paragraphs)
    for table in doc.tables:
        rows = [r for r in table.rows if len({id(c._tc) for c in r.cells}) >= 2]  # skip merged rows
        if not rows:
            continue
        table_words = sum(len(c.text.split()) for r in table.rows for c in {id(c._tc): c for c in r.cells}.values())
        # A layout table holds most of the resume; small tables for job lines or skills grids don't count.
        if table_words < (table_words + body_words) * 0.6:
            continue
        row = max(rows, key=lambda r: len({id(c._tc) for c in r.cells}))
        cells = list({id(c._tc): c for c in row.cells}.values())
        widths = [c.width.inches if c.width is not None else None for c in cells]
        if text_w and all(widths) and sum(widths) < text_w * 0.8:
            continue
        side = None
        if all(widths) and len(widths) >= 2 and abs(widths[0] - widths[-1]) > 0.1:
            side = "left" if widths[0] < widths[-1] else "right"
        return {"columns": 2, "split_x": None, "side_of_narrow": side}
    if len(sec._sectPr.xpath("./w:cols[@w:num='2']")):
        return {"columns": 2, "split_x": None, "side_of_narrow": None}
    return single


# ---------- entry points ----------

def inspect_resume(path: str) -> Facts:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return inspect_pdf(path)
    if ext == ".docx":
        return inspect_docx(path)
    raise ValueError(f"unsupported file type '{ext}': attach a .pdf or .docx")


def library_versions() -> dict:
    """Versions of Python and the libraries the scripts use (for checking Claude's sandbox)."""
    import importlib, platform
    out = {"python": platform.python_version()}
    for name, mod in (("reportlab", "reportlab"), ("pypdf", "pypdf"), ("pdfplumber", "pdfplumber"),
                      ("docx", "docx"), ("yaml", "yaml")):
        try:
            m = importlib.import_module(mod)
            out[name] = getattr(m, "__version__", None) or getattr(m, "Version", None) or "installed"
        except Exception:
            out[name] = "missing"
    return out


def main(argv: list) -> int:
    if argv == ["--versions"]:
        print(json.dumps(library_versions(), indent=1))
        return 0
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 4
    try:
        facts = inspect_resume(argv[0])
    except ValueError as e:
        print(f"INPUT ERROR: {e}", file=sys.stderr)
        return 4
    print(json.dumps(asdict(facts), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
