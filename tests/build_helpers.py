"""Helpers for builder tests."""
from __future__ import annotations

import copy
import io
import json
import subprocess
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
BUILDER = ROOT / "skill" / "scripts" / "build_resume.py"

BASIC = json.loads((FIX / "content_basic.json").read_text())
LETTER_BASIC = json.loads((FIX / "letter_basic.json").read_text())


def _section(c, sid):
    return next(s for s in c["sections"] if s["id"] == sid)


def with_bullet(c, bullet):
    c = copy.deepcopy(c); _section(c, "experience")["entries"][0]["bullets"].append(bullet); return c


def with_entry(c, entry):
    c = copy.deepcopy(c); _section(c, "experience")["entries"].append(entry); return c


def with_name(c, name):
    c = copy.deepcopy(c); c["profile"]["name"] = name; return c


def with_profile(c, profile):
    c = copy.deepcopy(c); c["profile"] = profile; return c


def without(c, key):
    c = copy.deepcopy(c); c.pop(key); return c


def with_section(c, section):
    c = copy.deepcopy(c); c["sections"].append(section); return c


def with_section_item(c, sid, item):
    c = copy.deepcopy(c); _section(c, sid)["items"].append(item); return c


def with_many_skills(c, n):
    c = copy.deepcopy(c)
    _section(c, "skills")["items"] += [[f"Area {i}", "Planning, reporting, field work, scheduling"] for i in range(n)]
    return c


def with_extra_bullets(c, n):
    c = copy.deepcopy(c)
    c["sections"][2]["entries"].append({"org": "Extra Work Ltd", "title": "Consultant", "location": "", "dates": "2014", "bullets": [
        f"Delivered environmental task {i} for a regional client, including field sampling, data review and a written summary." for i in range(n)]})
    return c


LONG = with_extra_bullets(BASIC, 16)
HUGE = with_extra_bullets(BASIC, 60)
HUGE_40 = with_extra_bullets(BASIC, 40)


def page_box(pdf: bytes):
    p = PdfReader(io.BytesIO(pdf)).pages[0]
    return (float(p.mediabox.width), float(p.mediabox.height))


def fonts_used(pdf: bytes) -> str:
    names = []
    for page in PdfReader(io.BytesIO(pdf)).pages:
        for f in page["/Resources"]["/Font"].values():
            names.append(str(f.get_object()["/BaseFont"]))
    return " ".join(names)


def x_of(pdf: bytes, needle: str) -> float:
    import pdfplumber
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        for w in doc.pages[0].extract_words():
            if needle in w["text"]:
                return w["x0"]
    raise AssertionError(f"{needle} not found")


PAGE_W = 612.0


def run_cli(content: dict, style_text: str, tmp_path: Path, *extra: str):
    cj = tmp_path / "content.json"; cj.write_text(json.dumps(content))
    sy = tmp_path / "style.yaml"; sy.write_text(style_text)
    return subprocess.run([sys.executable, str(BUILDER), str(cj), str(sy), str(tmp_path / "out.pdf"), *extra],
                          capture_output=True, text=True)
