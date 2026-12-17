from __future__ import annotations

import re

import pytest

from build_helpers import (BASIC, HUGE, LETTER_BASIC, LONG, fonts_used, page_box, run_cli, with_bullet,
                           with_entry, with_name, with_profile, with_section, without)
from build_resume import ats_font_problems, build
from style import Style


def test_basic_resume_fits_one_page():
    assert build(BASIC, Style()).pages == 1


def test_fonts_embedded_with_tounicode():
    assert ats_font_problems(build(BASIC, Style()).pdf) == []


def test_helvetica_fallback_passes_font_check():
    assert ats_font_problems(build(BASIC, Style(font="helvetica")).pdf) == []


def test_serif_font():
    assert "LiberationSerif" in fonts_used(build(BASIC, Style(font="liberation-serif")).pdf)


def test_section_order_followed():
    t = build(BASIC, Style(section_order=["education", "experience"])).text
    assert t.index("EDUCATION") < t.index("EXPERIENCE")


def test_custom_section_title_kept():
    assert "LICENSES & CERTIFICATIONS" in build(BASIC, Style()).text


def test_bold_markup_stripped():
    assert "**" not in build(with_bullet(BASIC, "Led **12** shoots"), Style()).text


def test_entry_missing_fields_no_dangling_separators():
    t = build(with_entry(BASIC, {"org": "Freelance", "title": "", "location": "", "dates": "2021 – Present", "bullets": []}), Style()).text
    assert "Freelance | 2021 - Present" in t and "|  |" not in t and not re.search(r"\|\s*$", t, re.M)


def test_non_ascii_round_trips():
    assert "Zoë Brûlé" in build(with_name(BASIC, "Zoë Brûlé"), Style()).text


def test_sparse_profile_header():
    c = with_profile(BASIC, {"name": "Adaeze", "contact": ["adaeze@example.com"], "portfolio": None})
    assert build(c, Style()).text.splitlines()[:2] == ["Adaeze", "adaeze@example.com"]


def test_no_silent_shrink():
    r = build(LONG, Style())
    assert r.pages == 2 and r.size == 10.5 and r.fits_at is not None


def test_allow_shrink_fits():
    r = build(LONG, Style(), allow_shrink=True)
    assert r.pages == 1 and r.size < 10.5


def test_overflow_exit_2(tmp_path):
    p = run_cli(HUGE, "base: classic", tmp_path)
    assert p.returncode == 2 and "FITS_AT_SMALLER: none" in p.stdout


def test_bad_style_exit_4(tmp_path):
    assert run_cli(BASIC, "columns: 3", tmp_path).returncode == 4


def test_bad_content_exit_4(tmp_path):
    assert run_cli(without(BASIC, "profile"), "base: classic", tmp_path).returncode == 4


def test_unknown_section_type_exit_4(tmp_path):
    assert run_cli(with_section(BASIC, {"id": "x", "title": "X", "type": "table"}), "base: classic", tmp_path).returncode == 4


def test_quiet_by_default(tmp_path):
    assert "EXPERIENCE" not in run_cli(BASIC, "base: classic", tmp_path).stdout


def test_text_flag_prints_text(tmp_path):
    assert "EXPERIENCE" in run_cli(BASIC, "base: classic", tmp_path, "--text").stdout


def test_a4_page_size():
    assert page_box(build(BASIC, Style(page_size="a4")).pdf) == pytest.approx((595.3, 841.9), abs=1)


def test_letter_one_page_single_column():
    assert build(LETTER_BASIC, Style(columns=2)).pages == 1


# --- final-review fixes: content shape validation (I1) ---
from build_helpers import BASIC as _B  # noqa: E402
import copy as _copy  # noqa: E402


def _mut(fn):
    c = _copy.deepcopy(_B); fn(c); return c


def test_bullets_as_string_exit_4(tmp_path):
    c = _mut(lambda c: c["sections"][2]["entries"][0].__setitem__("bullets", "One bullet"))
    assert run_cli(c, "base: classic", tmp_path).returncode == 4


def test_lines_as_string_exit_4(tmp_path):
    c = _mut(lambda c: c["sections"][3].__setitem__("lines", "BSc X"))
    assert run_cli(c, "base: classic", tmp_path).returncode == 4


def test_labeled_items_as_dicts_exit_4(tmp_path):
    c = _mut(lambda c: c["sections"][1].__setitem__("items", [{"label": "A", "items": "b"}]))
    assert run_cli(c, "base: classic", tmp_path).returncode == 4


def test_entries_as_strings_exit_4(tmp_path):
    c = _mut(lambda c: c["sections"][2].__setitem__("entries", ["Okafor, PM"]))
    assert run_cli(c, "base: classic", tmp_path).returncode == 4


# --- re-graded minor: skills_layout none drops only the skills section ---
def test_skills_layout_none_keeps_other_labeled_sections():
    c = with_section(BASIC, {"id": "languages", "title": "Languages", "type": "labeled", "items": [["French", "fluent"]]})
    t = build(c, Style(skills_layout="none")).text
    assert "LANGUAGES" in t and "SKILLS" not in t


# --- page length by years of experience ---
def test_overflow_reports_fits_on_two_pages_and_suggestion(tmp_path):
    p = run_cli(LONG, "base: classic", tmp_path, "--years", "11")
    assert p.returncode == 2
    assert "FITS_ON_TWO_PAGES: yes" in p.stdout and "PAGE_SUGGESTION: two-pages" in p.stdout


def test_early_career_overflow_gets_no_two_page_suggestion(tmp_path):
    p = run_cli(LONG, "base: classic", tmp_path, "--years", "3")
    assert p.returncode == 2 and "PAGE_SUGGESTION: none" in p.stdout


def test_two_page_build_reports_last_page_fill(tmp_path):
    p = run_cli(LONG, "base: classic\nmax_pages: 2", tmp_path)
    assert p.returncode == 0
    fill = float(next(l for l in p.stdout.splitlines() if l.startswith("LAST_PAGE_FILL:")).split()[1])
    assert 0 < fill < 1


def test_early_career_on_two_pages_suggests_one(tmp_path):
    p = run_cli(LONG, "base: classic\nmax_pages: 2", tmp_path, "--years", "2")
    assert "PAGE_SUGGESTION: one-page" in p.stdout


def test_bad_years_exit_4(tmp_path):
    assert run_cli(BASIC, "base: classic", tmp_path, "--years", "lots").returncode == 4
