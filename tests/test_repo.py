from __future__ import annotations

import re

import pytest

from conftest import (DENYLIST, FONTS, contact_hits, denylist_hits, load_denylist,
                      read_frontmatter, repo_text_files)

FONT_FILES = ["LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf",
              "LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf"]


def test_skill_frontmatter():
    fm = read_frontmatter("skill/SKILL.md")
    assert set(fm) <= {"name", "description", "metadata"} and fm["name"] == "job-application-assistant"
    assert re.fullmatch(r"\d+\.\d+\.\d+", fm["metadata"]["version"])


def test_bundled_fonts_present_with_license():
    assert all((FONTS / f).is_file() for f in FONT_FILES + ["LICENSE"])


def test_no_contact_data_in_repo():
    assert contact_hits(repo_text_files()) == []


def test_no_denylisted_terms_in_repo():
    if not DENYLIST.exists():
        pytest.skip(".privacy-denylist not present (kept only on the maintainer's machine)")
    assert denylist_hits(repo_text_files(), load_denylist()) == []


def test_readme_doc_links_exist():
    from conftest import ROOT
    links = re.findall(r"\]\((docs/[^)]+)\)", (ROOT / "README.md").read_text())
    assert links and [l for l in links if not (ROOT / l).exists()] == []
