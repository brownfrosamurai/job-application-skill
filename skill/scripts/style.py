"""Resume style: the settings the PDF builder reads from the user's `Resume Style.md` note.

load_style() accepts raw YAML or a markdown note holding one ```yaml block. A `base` preset
(classic, modern, compact) fills every field the YAML leaves out. Unknown keys and bad values
raise StyleError naming the key, so Claude can fix the note instead of guessing.
"""
from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass, field, fields
from typing import Optional

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS_DIR = os.path.join(HERE, "..", "assets", "styles")


class StyleError(ValueError):
    pass


@dataclass
class Style:
    base: str = "classic"
    columns: int = 1
    sidebar_side: str = "left"
    sidebar_width: float = 0.30
    sidebar_sections: list = field(default_factory=lambda: ["skills", "education", "certifications"])
    page_size: str = "letter"
    max_pages: int = 1
    font: str = "liberation-sans"
    size_body: float = 10.5
    heading_style: str = "caps-rule"
    accent_color: str = "#000000"
    section_order: list = field(default_factory=lambda: ["summary", "skills", "experience", "education", "certifications", "projects"])
    show_summary: bool = True
    skills_layout: str = "labeled-lines"
    date_position: str = "inline-right"
    entry_layout: str = "one-line"
    output_format: str = "ask"  # which file(s) to hand over: ask each time, or their saved choice
    bullet_char: str = "•"
    contact_layout: str = "one-line"
    declined: list = field(default_factory=list)


STYLE_FIELDS = tuple(f.name for f in fields(Style))

CHOICES = {
    "base": ("classic", "modern", "compact", "custom"),
    "columns": (1, 2),
    "sidebar_side": ("left", "right"),
    "page_size": ("letter", "a4"),
    "max_pages": (1, 2),
    "font": ("liberation-sans", "liberation-serif", "carlito", "helvetica"),
    "heading_style": ("caps-rule", "bold", "small-caps", "colored"),
    "skills_layout": ("labeled-lines", "comma-list", "none"),
    "date_position": ("inline-right", "own-line", "left-column"),
    "entry_layout": ("one-line", "two-line"),
    "output_format": ("ask", "pdf", "docx", "both"),
    "contact_layout": ("one-line", "two-line"),
}
RANGES = {"sidebar_width": (0.25, 0.40), "size_body": (9.0, 12.0)}
STRING_LISTS = ("sidebar_sections", "section_order", "declined")


def _yaml_text(text: str) -> str:
    m = re.search(r"```ya?ml\s*\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def _parse(text: str) -> dict:
    try:
        data = yaml.safe_load(_yaml_text(text)) or {}
    except yaml.YAMLError as e:
        raise StyleError(f"style YAML could not be read: {e}") from e
    if not isinstance(data, dict):
        raise StyleError("style YAML must be a set of key: value lines")
    return data


def _validate(key: str, value):
    if key not in STYLE_FIELDS:
        raise StyleError(f"unknown style key '{key}'")
    if key in CHOICES and value not in CHOICES[key]:
        raise StyleError(f"{key} must be one of {', '.join(map(str, CHOICES[key]))} (got {value!r})")
    if key in RANGES:
        lo, hi = RANGES[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
            raise StyleError(f"{key} must be a number from {lo} to {hi} (got {value!r})")
    if key in STRING_LISTS and not (isinstance(value, list) and all(isinstance(v, str) for v in value)):
        raise StyleError(f"{key} must be a list of names (got {value!r})")
    if key == "accent_color" and not (isinstance(value, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value)):
        raise StyleError(f"accent_color must look like #1F4E79 (got {value!r})")
    if key == "show_summary" and not isinstance(value, bool):
        raise StyleError(f"show_summary must be true or false (got {value!r})")
    if key == "bullet_char" and not (isinstance(value, str) and 1 <= len(value) <= 2):
        raise StyleError(f"bullet_char must be one character (got {value!r})")


def _preset(name: str) -> dict:
    if name == "custom":
        return {}
    path = os.path.join(PRESETS_DIR, f"{name}.yaml")
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_style(text: str) -> Style:
    data = _parse(text)
    for k, v in data.items():
        _validate(k, v)
    base = data.get("base", "classic")
    merged = {**_preset(base), **data}
    merged["base"] = base
    if "size_body" in merged:
        merged["size_body"] = float(merged["size_body"])
    if "sidebar_width" in merged:
        merged["sidebar_width"] = float(merged["sidebar_width"])
    return Style(**merged)


def style_to_yaml(style: Style) -> str:
    return yaml.safe_dump(asdict(style), sort_keys=False, allow_unicode=True)


def ats_risks(style: Style) -> list:
    risks = []
    if style.columns == 2:
        risks.append("two-columns")
    if style.date_position == "left-column":
        risks.append("dates-left-column")
    return risks


def _slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]", "", s or "")


def file_name(kind: str, last_name: str, employer: str) -> str:
    label = {"resume": "Resume", "letter": "CoverLetter"}[kind]
    parts = [p for p in (_slug(last_name), label, _slug(employer)) if p]
    return "_".join(parts) + ".pdf"


# ---------- page length by years of experience ----------
# Recruiter studies and hiring guides agree on bands: under 5 years, one page; 5-9 years, one page
# unless strong, relevant content would have to be cut; 10+ years, two pages is normal. See
# references/styles.md ("Page length").

def experience_band(years) -> Optional[str]:
    if years is None:
        return None
    if years < 5:
        return "early"
    return "mid" if years < 10 else "senior"


def default_max_pages(years, pages: Optional[int], words: int) -> int:
    """max_pages for a new style: their resume's own page count when known, else from years and length."""
    if pages:
        return min(max(int(pages), 1), 2)
    threshold = {"early": None, "mid": 750, "senior": 600, None: 700}[experience_band(years)]
    return 2 if threshold is not None and words > threshold else 1


def page_suggestion(years, max_pages: int, fits_on_two: Optional[bool]) -> Optional[str]:
    """Suggestion id for page length, or None.

    fits_on_two: None when the resume fit max_pages; True/False when a one-page resume overflowed and
    would (or wouldn't) fit on two pages at the style's own size.
    """
    band = experience_band(years)
    if band == "early" and max_pages == 2:
        return "one-page"
    if band in ("mid", "senior") and max_pages == 1 and fits_on_two:
        return "two-pages"
    return None
