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
