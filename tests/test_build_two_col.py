from __future__ import annotations

import re

from build_helpers import (BASIC, HUGE_40, PAGE_W, run_cli, with_many_skills, with_section_item, x_of)
from build_resume import ats_font_problems, build
from style import Style


def test_two_col_one_page():
    assert build(BASIC, Style(columns=2)).pages == 1


def test_two_col_keeps_all_sections():
    t = " ".join(build(BASIC, Style(columns=2)).text.split())  # narrow headings may wrap
    assert all(h in t for h in ["SUMMARY", "SKILLS", "EXPERIENCE", "EDUCATION", "LICENSES & CERTIFICATIONS"])


def test_two_col_fonts_ok():
    assert ats_font_problems(build(BASIC, Style(columns=2)).pdf) == []


def test_sidebar_left_by_default():
    assert x_of(build(BASIC, Style(columns=2)).pdf, "SKILLS") < PAGE_W / 2


def test_sidebar_right():
    assert x_of(build(BASIC, Style(columns=2, sidebar_side="right")).pdf, "SKILLS") > PAGE_W / 2


def test_long_url_in_sidebar_wraps():
    r = build(with_section_item(BASIC, "certifications", "https://portfolio.example.com/" + "a" * 120), Style(columns=2))
    assert r.pages == 1


def test_sidebar_overflow_reported(tmp_path):
    p = run_cli(with_many_skills(BASIC, 80), "columns: 2", tmp_path)
    assert p.returncode == 2 and "SIDEBAR_OVERFLOW: skills" in p.stdout


def test_two_col_two_pages_allowed():
    assert build(HUGE_40, Style(columns=2, max_pages=2)).pages == 2


def test_left_column_dates_order():
    lines = build(BASIC, Style(date_position="left-column")).text.splitlines()
    i = next(n for n, l in enumerate(lines) if "Okafor Environmental" in l)
    assert re.search(r"(19|20)\d\d", lines[i]) or re.search(r"(19|20)\d\d", lines[i - 1])


def test_cli_prints_ats_risks(tmp_path):
    assert "ATS_RISKS: two-columns" in run_cli(BASIC, "columns: 2", tmp_path).stdout
