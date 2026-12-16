"""Shared test helpers."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skill"
FONTS = SKILL / "assets" / "fonts"
DENYLIST = ROOT / ".privacy-denylist"
BINARY_SUFFIXES = {".ttf", ".pdf", ".docx", ".png", ".jpg", ".jpeg", ".zip", ".pyc"}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<!\d)\+?1?[ (.-]*(\d{3})[ ).-]+(\d{3})[ .-]+(\d{4})(?!\d)")


def read_frontmatter(path: str | Path) -> dict:
    text = Path(ROOT / path if not Path(path).is_absolute() else path).read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, f"no frontmatter in {path}"
    return yaml.safe_load(m.group(1)) or {}


def repo_text_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    files = []
    for line in out.splitlines():
        p = ROOT / line
        if p.is_file() and p.suffix.lower() not in BINARY_SUFFIXES and "fonts" not in p.parts:
            files.append(p)
    return files


def _texts(items) -> list[tuple[str, str]]:
    pairs = []
    for it in items:
        if isinstance(it, Path):
            pairs.append((str(it.relative_to(ROOT)) if it.is_relative_to(ROOT) else str(it), it.read_text(encoding="utf-8", errors="replace")))
        else:
            pairs.append(("<text>", it))
    return pairs


def contact_hits(items) -> list[str]:
    hits = []
    for name, text in _texts(items):
        for e in EMAIL_RE.findall(text):
            if not e.lower().endswith("@example.com") and not e.lower().endswith("@anthropic.com"):
                hits.append(f"{name}: {e}")
        for m in PHONE_RE.finditer(text):
            if m.group(2) != "555":
                hits.append(f"{name}: {m.group(0).strip()}")
    return hits


def load_denylist() -> list[str]:
    if not DENYLIST.exists():
        return []
    return [t.strip() for t in DENYLIST.read_text(encoding="utf-8").splitlines() if t.strip()]


def denylist_hits(items, terms) -> list[str]:
    hits = []
    for name, text in _texts(items):
        for t in terms:
            if re.search(r"(?<![\w])" + re.escape(t) + r"(?![\w])", text, re.I):
                hits.append(f"{name}: {t}")
    return hits
