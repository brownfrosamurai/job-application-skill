from __future__ import annotations

import re

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from conftest import contact_hits
from fixtures.make_fixtures import fixture_docx, fixture_image_pdf, fixture_pdf
from inspect_resume import inspect_resume
from style import Style

ROOT = Path(__file__).resolve().parent.parent
INSPECTOR = ROOT / "skill" / "scripts" / "inspect_resume.py"
EXTERNAL = ROOT / "tests" / "fixtures" / "external"
_labels_file = EXTERNAL / "labels.yaml"
EXTERNAL_LABELS = yaml.safe_load(_labels_file.read_text()) if _labels_file.exists() else {}
EXTERNAL_FILES = [EXTERNAL / n for n in EXTERNAL_LABELS]


def run_inspect(path):
    return subprocess.run([sys.executable, str(INSPECTOR), str(path)], capture_output=True, text=True)


def test_builder_two_col_pdf():
    f = inspect_resume(fixture_pdf(Style(columns=2)))
    assert f.readable and f.column_hint["columns"] == 2 and f.column_hint["side_of_narrow"] == "left"


def test_builder_single_col_pdf():
    assert inspect_resume(fixture_pdf(Style())).column_hint["columns"] == 1


def test_builder_pdf_facts():
    f = inspect_resume(fixture_pdf(Style(font="liberation-serif")))
    assert f.page_size == "letter" and f.fonts[0]["family"] == "serif" and f.body_size == 10.5
    assert any(h["text"] == "EXPERIENCE" for h in f.heading_lines)


def test_docx_serif_and_size():
    f = inspect_resume(fixture_docx(font="Georgia", size=11))
    assert (f.fonts[0]["family"], f.body_size) == ("serif", 11.0)


def test_docx_page_size_a4():
    assert inspect_resume(fixture_docx(a4=True)).page_size == "a4"


def test_docx_table_layout():
    assert inspect_resume(fixture_docx(table_layout=True)).column_hint["columns"] == 2


def test_docx_heading_color():
    f = inspect_resume(fixture_docx(heading_rgb="1F4E79"))
    assert "#1F4E79" in f.colors and any(h["color"] == "#1F4E79" for h in f.heading_lines)


def test_image_only_pdf_unreadable():
    f = inspect_resume(fixture_image_pdf())
    assert not f.readable and "scanned" in f.reason


def test_textbox_docx_unreadable():
    f = inspect_resume(fixture_docx(textboxes=True))
    assert not f.readable and "text boxes" in f.reason


def test_corrupt_file_unreadable(tmp_path):
    p = tmp_path / "cv.pdf"
    p.write_bytes(b"not a pdf")
    assert inspect_resume(str(p)).reason == "file could not be opened"


def test_corrupt_docx_unreadable(tmp_path):
    p = tmp_path / "cv.docx"
    p.write_bytes(b"not a zip")
    assert inspect_resume(str(p)).reason == "file could not be opened"


def test_cli_json(tmp_path):
    p = run_inspect(fixture_docx())
    assert p.returncode == 0 and json.loads(p.stdout)["readable"] is True


def test_cli_unsupported_ext(tmp_path):
    f = tmp_path / "cv.pages"
    f.write_bytes(b"x")
    assert run_inspect(f).returncode == 4


@pytest.mark.skipif(not EXTERNAL_LABELS, reason="add fake-data resumes + labels.yaml to tests/fixtures/external/ (plan Task 0)")
@pytest.mark.parametrize("name", list(EXTERNAL_LABELS) or ["none"])
def test_external_fixtures_match_labels(name):
    label = EXTERNAL_LABELS[name]
    f = inspect_resume(str(EXTERNAL / name))
    assert f.readable and f.column_hint["columns"] == label["columns"]
    assert f.page_size == label["page_size"] and f.fonts[0]["family"] == label["family"]


@pytest.mark.skipif(not EXTERNAL_LABELS, reason="no external fixtures yet")
def test_external_fixtures_contain_no_contact_data():
    assert all(contact_hits([inspect_resume(str(p)).text]) == [] for p in EXTERNAL_FILES)


def test_builder_two_col_right_sidebar_pdf():
    f = inspect_resume(fixture_pdf(Style(columns=2, sidebar_side="right"), name="two-col-right.pdf"))
    assert f.column_hint["columns"] == 2 and f.column_hint["side_of_narrow"] == "right"


# --- final-review fixes ---
def test_two_col_pdf_text_keeps_columns_apart():
    f = inspect_resume(fixture_pdf(Style(columns=2), name="two-col-text.pdf"))
    lines = f.text.splitlines()
    assert not any("Scheduling" in l and "Environmental project manager" in l for l in lines)
    assert f.text.index("SKILLS") < f.text.index("EDUCATION") < f.text.index("SUMMARY")
    sides = {h["text"]: h["side"] for h in f.heading_lines}
    assert sides.get("SKILLS") == "left" and sides.get("SUMMARY") == "right"


def test_docx_small_table_in_one_column_resume():
    assert inspect_resume(fixture_docx(job_table=True)).column_hint["columns"] == 1


def test_docx_layout_table_with_merged_header_side():
    f = inspect_resume(fixture_docx(table_layout=True, merged_header=True))
    assert f.column_hint == {"columns": 2, "split_x": None, "side_of_narrow": "left"}


def test_docx_header_text_included():
    assert "jordan.reyes@example.com" in inspect_resume(fixture_docx(header_contact=True)).text


def test_docx_pages_unknown():
    assert inspect_resume(fixture_docx()).pages is None


def test_docx_pages_from_word_metadata(tmp_path):
    import shutil, zipfile
    src = fixture_docx()
    dst = tmp_path / "with-pages.docx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "docProps/app.xml":
                words = len(inspect_resume(src).text.split())
                data = re.sub(rb"<Pages>\d+</Pages>", b"<Pages>2</Pages>", data)
                data = re.sub(rb"<Words>\d+</Words>", f"<Words>{words}</Words>".encode(), data)
            zout.writestr(item, data)
    assert inspect_resume(str(dst)).pages == 2


# --- security fixes (v0.2.3) ---
def test_docx_zip_bomb_refused(tmp_path):
    import time, zipfile
    src, bomb = fixture_docx(), tmp_path / "bomb.docx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            zout.writestr(item, zin.read(item.filename))
        zout.writestr("word/media/padding.bin", b"\0" * (60 * 1024 * 1024))
    t0 = time.time()
    f = inspect_resume(str(bomb))
    assert f.readable is False and "too large" in f.reason and time.time() - t0 < 5


def test_pdf_parse_error_is_unreadable(tmp_path, monkeypatch):
    import inspect_resume as ir
    good = fixture_pdf(Style(), name="ok-for-crash.pdf")
    def boom(*a, **k):
        raise RuntimeError("parser crashed")
    monkeypatch.setattr(ir, "pdf_columns", boom)
    f = ir.inspect_resume(good)
    assert f.readable is False and f.reason


def test_pdf_page_cap(tmp_path):
    from build_resume import build
    from build_helpers import BASIC, with_extra_bullets
    import inspect_resume as ir
    pdf = tmp_path / "long.pdf"
    pdf.write_bytes(build(with_extra_bullets(BASIC, 400), Style(max_pages=2), allow_shrink=True).pdf)
    f = ir.inspect_resume(str(pdf))
    assert f.pages > ir.MAX_PDF_PAGES and f.readable
    assert f.text.count("environmental task") < 400


def test_versions_flag():
    import subprocess, sys, json
    from conftest import SKILL
    p = subprocess.run([sys.executable, str(SKILL / "scripts" / "inspect_resume.py"), "--versions"],
                       capture_output=True, text=True)
    v = json.loads(p.stdout)
    assert p.returncode == 0 and {"python", "reportlab", "pypdf", "pdfplumber", "docx", "yaml"} <= set(v)
