from __future__ import annotations

import re

import yaml

from conftest import SKILL, read_frontmatter
from style import STYLE_FIELDS, Style, load_style

TEMPLATE = SKILL / "assets" / "vault-template" / "Job Search"
EXPECTED_NOTES = {"Start Here.md", "Profile.md", "Master Resume.md", "Fact Bank.md", "Resume Style.md",
                  "Applications Tracker.md", "Stories.md", "Job Postings"}
PROFILE_KEYS = {"template_version", "name", "last_name", "email", "phone", "location", "portfolio", "linkedin",
                "country", "field", "target_roles", "years_experience", "years_as_of", "licenses_certifications",
                "work_authorization", "never_mention"}
TRACKER_HEADER = "| Employer | Role | Date Applied | Status | Posting | Next Action | Follow-up Date |"
MASTER_HEADINGS = ["Summary", "Experience", "Education", "Licenses & Certifications", "Projects", "Tailored versions"]


def headings(path):
    return re.findall(r"^## (.+)$", path.read_text(encoding="utf-8"), re.M)


def yaml_block(path):
    return yaml.safe_load(re.search(r"```yaml\n(.*?)```", path.read_text(encoding="utf-8"), re.S).group(1))


def test_all_notes_exist():
    assert {p.name for p in TEMPLATE.iterdir()} == EXPECTED_NOTES


def test_profile_keys():
    fm = read_frontmatter(TEMPLATE / "Profile.md")
    assert set(fm) == PROFILE_KEYS and fm["template_version"] == 1


def test_style_note_loads():
    assert load_style((TEMPLATE / "Resume Style.md").read_text()) == Style()


def test_style_note_has_every_field():
    assert set(yaml_block(TEMPLATE / "Resume Style.md")) == set(STYLE_FIELDS)


def test_tracker_header():
    text = (TEMPLATE / "Applications Tracker.md").read_text()
    assert TRACKER_HEADER in text and "## Status legend" in text and "Prep in progress" in text


def test_master_resume_headings():
    assert headings(TEMPLATE / "Master Resume.md") == MASTER_HEADINGS


def test_fact_bank_heading():
    assert headings(TEMPLATE / "Fact Bank.md") == ["Confirmed"]
