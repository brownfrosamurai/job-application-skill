"""Generate persona resumes into tests/out/personas/ (fictional people only)."""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor

from build_resume import build
from style import load_style

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out" / "personas"


def _out(name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    return OUT / name


def build_cd_pdf() -> str:
    d = HERE / "creative-director"
    content = json.loads((d / "resume.json").read_text())
    style = load_style((d / "style.yaml").read_text())
    p = _out("cd-resume.pdf")
    p.write_bytes(build(content, style).pdf)
    return str(p)


def _docx(lines, font: str, size: float, name: str, heading_rgb: str | None = None) -> str:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for line in lines:
        heading = line.isupper()
        par = doc.add_paragraph()
        run = par.add_run(line.lstrip("- "))
        if line.startswith("- "):
            par.style = doc.styles["List Bullet"]
        run.font.name, run.font.size = font, Pt(size + (1.5 if heading else 0))
        if heading:
            run.bold = True
            if heading_rgb:
                run.font.color.rgb = RGBColor.from_string(heading_rgb)
    p = _out(name)
    doc.save(str(p))
    return str(p)


def build_pm_docx() -> str:
    lines = (HERE / "env-pm" / "resume.txt").read_text().splitlines()
    return _docx([l for l in lines if l.strip()], "Georgia", 11, "pm-resume.docx")


def build_nurse_docx() -> str:
    lines = (HERE / "nurse" / "resume.txt").read_text().splitlines()
    return _docx([l for l in lines if l.strip()], "Calibri", 10.5, "rn-resume.docx", heading_rgb="2E6B5E")


if __name__ == "__main__":
    print(build_cd_pdf(), build_pm_docx(), build_nurse_docx())
