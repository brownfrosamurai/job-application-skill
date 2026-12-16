from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import read_frontmatter
from inspect_resume import inspect_resume
from personas.build_personas import build_cd_pdf, build_nurse_docx, build_pm_docx

PERSONAS = Path(__file__).resolve().parent / "personas"
NAMES = ["creative-director", "env-pm", "nurse"]


def test_persona_resumes_inspect_as_intended():
    cd, pm, rn = inspect_resume(build_cd_pdf()), inspect_resume(build_pm_docx()), inspect_resume(build_nurse_docx())
    assert cd.column_hint["columns"] == 2 and cd.colors
    assert pm.column_hint["columns"] == 1 and pm.fonts[0]["family"] == "serif"
    assert rn.readable and rn.page_size == "letter"


@pytest.mark.parametrize("persona", NAMES)
def test_persona_has_postings_and_graders(persona):
    d = PERSONAS / persona
    postings = list(d.glob("posting-*.md"))
    assert postings and len(list((d / "graders").glob("*.md"))) >= 9 and (d / "profile.md").is_file()
    if persona != "nurse":
        assert len(postings) == 2 and sum(bool(read_frontmatter(p).get("blocker")) for p in postings) == 1


@pytest.mark.parametrize("persona", NAMES)
def test_persona_profile_is_fictional(persona):
    fm = read_frontmatter(PERSONAS / persona / "profile.md")
    assert fm["email"].endswith("@example.com") and re.search(r"555-01\d\d", fm["phone"])
