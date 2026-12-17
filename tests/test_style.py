from __future__ import annotations

import pytest

from style import Style, StyleError, ats_risks, file_name, load_style, style_to_yaml, STYLE_FIELDS

NOTE_WITH_BLOCK = """# Resume Style

```yaml
base: classic
columns: 2
```

## Description
Two columns.
"""


def test_defaults_are_classic():
    assert load_style("base: classic") == Style()


def test_markdown_note_yaml_block():
    assert load_style(NOTE_WITH_BLOCK).columns == 2


def test_preset_fills_missing_fields():
    s = load_style("base: modern\ncolumns: 2")
    assert (s.accent_color, s.columns) == ("#1F4E79", 2)


def test_bad_value_names_key():
    with pytest.raises(StyleError, match="date_position"):
        load_style("date_position: middle")


def test_unknown_key_rejected():
    with pytest.raises(StyleError, match="colour"):
        load_style("colour: red")


def test_yaml_round_trip():
    s = load_style("base: compact\ndeclined: [two-columns]")
    assert load_style(style_to_yaml(s)) == s


def test_ats_risks_order():
    assert ats_risks(Style(columns=2, date_position="left-column")) == ["two-columns", "dates-left-column"]


def test_ats_risks_none():
    assert ats_risks(Style(max_pages=2)) == []


def test_file_name():
    assert file_name("resume", "Okafor", "Stantec Inc.") == "Okafor_Resume_StantecInc.pdf"


def test_file_name_single_name():
    assert file_name("letter", "Adaeze", "WSP") == "Adaeze_CoverLetter_WSP.pdf"


def test_style_fields_match_dataclass():
    assert set(STYLE_FIELDS) == set(Style().__dict__)


def test_out_of_range_size_rejected():
    with pytest.raises(StyleError, match="size_body"):
        load_style("size_body: 20")


# --- page length by years of experience ---
from style import default_max_pages, experience_band, page_suggestion  # noqa: E402


@pytest.mark.parametrize("years,band", [(None, None), (0, "early"), (4.9, "early"), (5, "mid"), (9.9, "mid"), (10, "senior"), (25, "senior")])
def test_experience_band(years, band):
    assert experience_band(years) == band


def test_default_pages_follows_their_resume_when_known():
    assert default_max_pages(2, pages=2, words=900) == 2
    assert default_max_pages(15, pages=1, words=300) == 1
    assert default_max_pages(15, pages=3, words=1500) == 2


@pytest.mark.parametrize("years,words,expected", [(2, 900, 1), (7, 600, 1), (7, 800, 2), (12, 500, 1), (12, 650, 2), (None, 800, 2), (None, 500, 1)])
def test_default_pages_for_word_files_uses_years(years, words, expected):
    assert default_max_pages(years, pages=None, words=words) == expected


@pytest.mark.parametrize("years,max_pages,fits_on_two,expected", [
    (2, 2, None, "one-page"),        # early career on two pages
    (2, 1, True, None),              # early career that overflows: cut, never offer page two
    (7, 1, True, "two-pages"),       # mid career, would otherwise cut strong content
    (12, 1, True, "two-pages"),
    (12, 1, None, None),             # fits on one page: one page is fine
    (12, 1, False, None),            # doesn't fit on two either: cut
    (12, 2, None, None),
    (None, 1, True, None),           # unknown years: no advice
])
def test_page_suggestion(years, max_pages, fits_on_two, expected):
    assert page_suggestion(years, max_pages, fits_on_two) == expected


def test_output_format_field():
    assert load_style("").output_format == "ask"
    for v in ("pdf", "docx", "both"):
        assert load_style(f"output_format: {v}").output_format == v
    with pytest.raises(StyleError):
        load_style("output_format: rtf")
