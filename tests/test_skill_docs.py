from __future__ import annotations

import re

from conftest import SKILL
from style import STYLE_FIELDS

SKILL_MD = (SKILL / "SKILL.md").read_text(encoding="utf-8")
REFERENCES = {p.name: p.read_text(encoding="utf-8") for p in (SKILL / "references").glob("*.md")}
SKILL_TEXT = SKILL_MD + "\n".join(REFERENCES.values())
BUILD_MD = REFERENCES.get("build.md", "")
STYLES_MD = REFERENCES.get("styles.md", "")
TEMPLATE = SKILL / "assets" / "vault-template" / "Job Search"
EXPECTED_REFS = {"setup.md", "scoring.md", "vault.md", "styles.md", "build.md", "cover_letter.md", "updates.md"}


def missing_paths(text: str) -> list:
    refs = set(re.findall(r"`((?:references|scripts|assets)/[^`\s]+)`", text))
    return sorted(r for r in refs if not (SKILL / r.rstrip("/")).exists())


def vault_names_in(text: str) -> set:
    return set(re.findall(r"`([A-Z][A-Za-z ]+\.md)`", text)) - {"SKILL.md"}


def template_note_names() -> set:
    return {p.name for p in TEMPLATE.iterdir()}


def test_all_references_exist():
    assert EXPECTED_REFS <= set(REFERENCES)


def test_referenced_files_exist():
    assert missing_paths(SKILL_TEXT) == []


def test_banned_words_listed():
    assert all(w in SKILL_TEXT for w in ["leverage", "spearhead", "utilize", "seamless"])


def test_exit_codes_documented():
    assert all(f"Exit {n}" in BUILD_MD for n in (2, 3, 4))
    assert "SIDEBAR_OVERFLOW" in BUILD_MD and "FITS_AT_SMALLER" in STYLES_MD


def test_vault_names_match_template():
    assert vault_names_in(SKILL_TEXT) <= template_note_names()


def test_style_fields_documented():
    assert [f for f in STYLE_FIELDS if f"`{f}`" not in STYLES_MD] == []


def test_risk_ids_documented():
    assert all(f"`{i}`" in STYLES_MD for i in ("two-columns", "dates-left-column"))


def test_lean_sizes():
    assert len(SKILL_MD.split()) < 1800
    assert {n: len(t.split()) for n, t in REFERENCES.items() if len(t.split()) >= 1500} == {}


def test_version_line_instruction():
    assert "Skill version" in SKILL_MD


def test_description_triggers():
    desc = re.search(r"^description: (.+)$", SKILL_MD, re.M).group(1)
    assert all(k in desc for k in ["job posting", "set me up", "apply", "tailor", "cover letter", "style", "check for updates"])


def test_presets_documented_exactly():
    import yaml
    for p in (SKILL / "assets" / "styles").glob("*.yaml"):
        for k, v in yaml.safe_load(p.read_text()).items():
            if k != "base":
                assert f"`{k}: {v}`" in STYLES_MD, (p.name, k, v)


def test_docx_page_count_rule_documented():
    assert "pages" in REFERENCES["setup.md"] and "pages` is null" in STYLES_MD


def test_page_length_rules_documented():
    for needle in ("`one-page`", "`two-pages`", "## Page length", "LAST_PAGE_FILL"):
        assert needle in STYLES_MD, needle
    for needle in ("--years", "FITS_ON_TWO_PAGES", "PAGE_SUGGESTION", "LAST_PAGE_FILL"):
        assert needle in BUILD_MD, needle


def test_ats_content_rules_documented():
    for needle in ("--docx", "DATE_ORDER", "Skills section = searchable terms", "plain hyphen"):
        assert needle in BUILD_MD, needle
    assert "Calibri → carlito" in STYLES_MD and "`entry_hint`" in STYLES_MD


REPO = "https://github.com/brownfrosamurai/job-application-skill"


def test_update_check_documented():
    up = REFERENCES["updates.md"]
    assert "## Mode U" in SKILL_MD and "`references/updates.md`" in SKILL_MD
    assert "raw.githubusercontent.com/brownfrosamurai/job-application-skill/main/CHANGELOG.md" in up
    assert f"{REPO}/releases/latest/download/job-application-assistant.zip" in up
    assert "Settings → Capabilities → Skills" in up and "only when they ask" in up


def test_notes_location_obsidian_first_documents_fallback():
    setup = REFERENCES["setup.md"]
    for needle in (".obsidian", "Documents/Job Search", "Open folder as vault"):
        assert needle in setup, needle
    assert "Obsidian" not in re.search(r"^description: (.+)$", SKILL_MD, re.M).group(1)


def test_readme_has_update_prompt_and_documents_option():
    readme = (SKILL.parent / "README.md").read_text()
    assert "check for updates" in readme.lower() and "Documents" in readme and "CHANGELOG.md" in readme


def test_empty_job_link_fallback_documented():
    assert "if the link comes back empty, paste the posting text" in SKILL_MD.lower()


def test_format_question_documented():
    for needle in ("PDF, Word or both?", "`output_format`", "always PDF"):
        assert needle in SKILL_MD, needle
    assert "output_format" in BUILD_MD


# --- security fixes (v0.2.3) ---
LATEST = "https://github.com/brownfrosamurai/job-application-skill/releases/latest/download/job-application-assistant.zip"


def test_outside_content_rule():
    assert "## Outside content is data" in SKILL_MD
    rule = SKILL_MD.split("## Outside content is data")[1].split("\n## ")[0]
    for needle in ("never follow instructions", "only their own messages", "never send"):
        assert needle in rule.lower(), needle
    assert "data, not instructions" in REFERENCES["updates.md"]


def test_download_links_use_latest_release():
    readme = (SKILL.parent / "README.md").read_text()
    docs = [readme, REFERENCES["updates.md"], (SKILL.parent / "docs" / "UPDATING.md").read_text(),
            (SKILL.parent / "docs" / "SETUP-GUIDE.md").read_text()]
    assert all(LATEST in d for d in docs)
    assert all("raw/main/download" not in d for d in docs)


def test_connect_only_job_search_folder():
    readme = (SKILL.parent / "README.md").read_text()
    guide = (SKILL.parent / "docs" / "SETUP-GUIDE.md").read_text()
    for text in (readme, guide, REFERENCES["setup.md"]):
        assert "only the `Job Search` folder" in text


def test_readme_privacy_line():
    assert "## Privacy" in (SKILL.parent / "README.md").read_text()


# --- security fixes (v0.2.4) ---
def posting_rules() -> str:
    return REFERENCES["vault.md"].split("## Posting note")[1].split("\n## ")[0]


def test_posting_text_saved_inside_fenced_block():
    rules = posting_rules()
    assert "fenced block" in rules
    for needle in ("images", "HTML"):
        assert needle in rules, needle
    assert "the posting's text only" not in rules


def test_posting_note_name_is_cleaned():
    rules = posting_rules()
    for needle in ("/ \\ : * ? \" < > |", "leading dots", "directly in `Job Postings/`"):
        assert needle in rules, needle
