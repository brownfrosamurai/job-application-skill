"""ATS-safety features: two-line job layout, ASCII dates, date-order warning, Carlito, Word output."""
from __future__ import annotations

import copy

from docx import Document

from build_helpers import BASIC, run_cli
from build_resume import build, date_order_problems, write_docx
from inspect_resume import inspect_resume
from style import Style, load_style

EN = "–"


def _with_dates(c, dates_list):
    c = copy.deepcopy(c)
    exp = next(s for s in c["sections"] if s["id"] == "experience")
    for e, d in zip(exp["entries"], dates_list):
        e["dates"] = d
    return c


def test_dates_are_ascii_in_pdf():
    c = _with_dates(BASIC, [f"Jun 2023 {EN} Present", f"Jan 2019 — May 2023"])
    t = build(c, Style()).text
    assert "Jun 2023 - Present" in t and "Jan 2019 - May 2023" in t and EN not in t and "—" not in t


def test_two_line_layout_keeps_dates_on_org_line_and_title_below():
    r = build(BASIC, Style(entry_layout="two-line"))
    exp = next(s for s in BASIC["sections"] if s["id"] == "experience")["entries"][0]
    lines = r.text.splitlines()
    org_line = next(l for l in lines if l.startswith(exp["org"]))
    assert exp["dates"].replace(EN, "-") in org_line and exp["title"] not in org_line
    assert lines[lines.index(org_line) + 1].strip() == exp["title"]


def test_two_line_dates_are_right_aligned():
    import io, pdfplumber
    r = build(BASIC, Style(entry_layout="two-line"))
    exp = next(s for s in BASIC["sections"] if s["id"] == "experience")["entries"][0]
    year = exp["dates"].split()[-1]
    with pdfplumber.open(io.BytesIO(r.pdf)) as d:
        p = d.pages[0]
        w = [w for w in p.extract_words() if w["text"] == year][0]
        assert w["x1"] > p.width * 0.85


def test_date_order_problems():
    c = _with_dates(BASIC, ["Jan 2019 - May 2020", "Jun 2023 - Present"])
    probs = date_order_problems(c)
    assert len(probs) == 1 and "listed after" in probs[0]
    assert date_order_problems(BASIC) == []


def test_cli_prints_date_order(tmp_path):
    c = _with_dates(BASIC, ["Jan 2019 - May 2020", "Jun 2023 - Present"])
    p = run_cli(c, "base: classic", tmp_path)
    assert "DATE_ORDER:" in p.stdout


def test_carlito_font_embeds_and_passes_ats_check(tmp_path):
    p = run_cli(BASIC, "base: classic\nfont: carlito", tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    from build_helpers import fonts_used
    assert "Carlito" in fonts_used((tmp_path / "out.pdf").read_bytes())


def test_docx_output_is_ats_safe(tmp_path):
    out = tmp_path / "r.docx"
    style = Style(font="carlito", entry_layout="two-line", heading_style="colored", accent_color="#1F3864")
    write_docx(BASIC, style, str(out), size=10.0, margin_in=0.6)
    doc = Document(str(out))
    assert doc.tables == [] and not doc.sections[0].header.paragraphs[0].text.strip()
    f = inspect_resume(str(out))
    assert f.column_hint["columns"] == 1 and f.fonts[0]["name"] == "Calibri"
    assert BASIC["profile"]["contact"][0] in f.text and EN not in f.text
    exp = next(s for s in BASIC["sections"] if s["id"] == "experience")["entries"][0]
    org_line = next(l for l in f.text.splitlines() if l.startswith(exp["org"]))
    assert "\t" in org_line and exp["dates"].replace(EN, "-") in org_line
    assert "#1F3864" in f.colors


def test_cli_docx_flag(tmp_path):
    p = run_cli(BASIC, "base: classic", tmp_path, "--docx", str(tmp_path / "out.docx"))
    assert p.returncode == 0 and (tmp_path / "out.docx").exists() and "DOCX:" in p.stdout


def test_entry_layout_validated():
    import pytest
    from style import StyleError
    assert load_style("entry_layout: two-line").entry_layout == "two-line"
    with pytest.raises(StyleError):
        load_style("entry_layout: three-line")


def test_inspector_detects_entry_layout(tmp_path):
    for layout in ("one-line", "two-line"):
        st = Style(entry_layout=layout)
        pdf = tmp_path / f"{layout}.pdf"
        pdf.write_bytes(build(BASIC, st).pdf)
        docx = tmp_path / f"{layout}.docx"
        write_docx(BASIC, st, str(docx), size=10.5, margin_in=0.6)
        assert inspect_resume(str(pdf)).entry_hint == layout
        assert inspect_resume(str(docx)).entry_hint == layout


def test_date_order_accepts_most_recent_end_first():
    c = _with_dates(BASIC, ["Nov 2020 - Jun 2022", "Jan 2021 - Jun 2021"])  # overlapping; ends earlier
    assert date_order_problems(c) == []
    c = _with_dates(BASIC, ["Jan 2021 - Jun 2021", "Nov 2020 - Present"])
    assert len(date_order_problems(c)) == 1


def test_two_line_org_aligns_with_body_text():
    import io, pdfplumber
    r = build(BASIC, Style(entry_layout="two-line"))
    exp = next(s for s in BASIC["sections"] if s["id"] == "experience")["entries"][0]
    with pdfplumber.open(io.BytesIO(r.pdf)) as d:
        words = d.pages[0].extract_words()
    org_x = next(w["x0"] for w in words if w["text"] == exp["org"].split()[0])
    title_x = next(w["x0"] for w in words if w["text"] == exp["title"].split()[0] and w["x0"] < 100)
    summary_x = next(w["x0"] for w in words if w["text"] == "SUMMARY")
    assert abs(org_x - summary_x) < 1.5 and abs(title_x - summary_x) < 1.5
