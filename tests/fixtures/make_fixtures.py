"""Generate inspector fixtures into tests/out/ at test time (fictional data only)."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401  (keeps python-docx import surface explicit)
from docx.oxml import parse_xml
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

from build_helpers import BASIC
from build_resume import build

OUT = Path(__file__).resolve().parent.parent / "out"
LINES = [
    "Jordan Reyes", "jordan.reyes@example.com | 403-555-0142 | Calgary, AB",
    "SUMMARY", "Environmental project manager with 8 years delivering site assessments and remediation projects for municipal clients.",
    "EXPERIENCE", "Okafor Environmental | Project Manager | 2019 – Present",
    "Managed 14 Phase II assessments a year for municipal clients, each delivered within budget and on schedule.",
    "Led a 6-person field team through a 9-month remediation of a former fuel depot near the river.",
    "EDUCATION", "BSc Environmental Science, University of Alberta, 2015",
]


def _out(name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    return OUT / name


def fixture_pdf(style, name: str | None = None) -> str:
    p = _out(name or f"built-{style.columns}col-{style.font}.pdf")
    p.write_bytes(build(BASIC, style).pdf)
    return str(p)


def fixture_image_pdf() -> str:
    p = _out("image-only.pdf")
    c = canvas.Canvas(str(p), pagesize=LETTER)
    for i in range(12):
        c.rect(72, 700 - i * 40, 400, 18, fill=1)
    c.save()
    return str(p)


def fixture_docx(font: str = "Calibri", size: float = 10.5, table_layout: bool = False,
                 heading_rgb: str | None = None, textboxes: bool = False, a4: bool = False,
                 job_table: bool = False, merged_header: bool = False, header_contact: bool = False) -> str:
    doc = Document()
    sec = doc.sections[0]
    if a4:
        sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
    else:
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)

    def para(container, text, heading=False):
        par = container.add_paragraph()
        run = par.add_run(text)
        run.font.name = font
        run.font.size = Pt(size + (2 if heading else 0))
        if heading:
            run.bold = True
            if heading_rgb:
                run.font.color.rgb = RGBColor.from_string(heading_rgb)
        return par

    if textboxes:
        para(doc, "Jordan Reyes")
        xml = ('<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
               'xmlns:v="urn:schemas-microsoft-com:vml"><w:r><w:pict><v:shape><v:textbox><w:txbxContent>'
               + "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in LINES)
               + "</w:txbxContent></v:textbox></v:shape></w:pict></w:r></w:p>")
        doc.element.body.append(parse_xml(xml))
    elif table_layout:
        table = doc.add_table(rows=2 if merged_header else 1, cols=2)
        if merged_header:
            top = table.rows[0].cells[0].merge(table.rows[0].cells[1])
            para(top, "Jordan Reyes", heading=True)
        left, right = table.rows[-1].cells
        left.width, right.width = Inches(2.2), Inches(4.8)
        for line in LINES[:2] + ["SKILLS", "Scheduling, budgets, permitting, ArcGIS"]:
            para(left, line, heading=line.isupper())
        for line in LINES[2:]:
            para(right, line, heading=line.isupper())
    else:
        lines = LINES[2:] if header_contact else LINES
        if header_contact:
            for line in LINES[:2]:
                para(sec.header, line)
        for line in lines:
            para(doc, line, heading=line.isupper())
        if job_table:
            t = doc.add_table(rows=2, cols=2)
            for row, (org, dates) in zip(t.rows, [("Okafor Environmental, Project Manager", "2019 – Present"),
                                                    ("Prairie Water Group, Scientist", "2016 – 2019")]):
                para(row.cells[0], org)
                para(row.cells[1], dates)
    name = f"docx-{font}-{size}-{'tbl' if table_layout else 'flat'}-{heading_rgb or 'k'}-{'tb' if textboxes else 'n'}-{'a4' if a4 else 'us'}-{int(job_table)}{int(merged_header)}{int(header_contact)}.docx"
    p = _out(name)
    doc.save(str(p))
    return str(p)
