from __future__ import annotations

import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
VERSION = re.search(r'version: "([\d.]+)"', (ROOT / "skill" / "SKILL.md").read_text()).group(1)
IGNORE = shutil.ignore_patterns(".venv", ".git", "dist", "out", ".superpowers", "__pycache__", ".pytest_cache")


def make_repo(tmp_path: Path, changelog_top: str = f"## {VERSION} - 2026-12-20", dirty: bool = False) -> Path:
    repo = tmp_path / "repo"
    shutil.copytree(ROOT, repo, ignore=IGNORE)
    cl = repo / "CHANGELOG.md"
    lines = cl.read_text().splitlines()
    i = next(n for n, l in enumerate(lines) if l.startswith("## "))
    lines[i] = changelog_top
    cl.write_text("\n".join(lines) + "\n")
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-qm", "snapshot"]):
        subprocess.run(cmd, cwd=repo, check=True, env=env, capture_output=True)
    if dirty:
        (repo / "README.md").write_text("changed\n")
    return repo


def dry_run(repo: Path):
    env = {**os.environ, "JAS_RELEASE_SKIP_TESTS": "1"}
    return subprocess.run(["bash", "scripts/release.sh", "--dry-run"], cwd=repo, env=env, capture_output=True, text=True)


@pytest.fixture
def released(tmp_path):
    repo = make_repo(tmp_path)
    p = dry_run(repo)
    assert p.returncode == 0, p.stdout + p.stderr
    return repo / "dist" / f"job-application-assistant-{VERSION}.zip"


def zip_names(path: Path) -> list:
    with zipfile.ZipFile(path) as z:
        return z.namelist()


def test_zip_layout(released):
    names = zip_names(released)
    assert "job-application-assistant/SKILL.md" in names
    assert "job-application-assistant/assets/vault-template/Job Search/Profile.md" in names
    assert "job-application-assistant/scripts/build_resume.py" in names
    assert not any("__pycache__" in n or "/tests/" in n or n.startswith("tests/") for n in names)


def test_zip_under_8mb(released):
    assert released.stat().st_size < 8 * 1024 * 1024


def test_changelog_mismatch_fails(tmp_path):
    p = dry_run(make_repo(tmp_path, changelog_top="## 9.9.9 - 2026-12-20"))
    assert p.returncode == 1 and "CHANGELOG" in p.stdout + p.stderr


def test_changelog_undated_fails(tmp_path):
    assert dry_run(make_repo(tmp_path, changelog_top=f"## {VERSION} - unreleased")).returncode == 1


def test_dirty_tree_fails(tmp_path):
    p = dry_run(make_repo(tmp_path, dirty=True))
    assert p.returncode == 1 and "uncommitted" in p.stdout + p.stderr


def test_version_lines_must_match(tmp_path):
    repo = make_repo(tmp_path)
    skill = repo / "skill" / "SKILL.md"
    skill.write_text(skill.read_text().replace(f"Skill version {VERSION}", "Skill version 0.0.9", 1))
    subprocess.run(["git", "commit", "-qam", "drift"], cwd=repo, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})
    assert dry_run(repo).returncode == 1


def test_dry_run_refreshes_download_copy(released):
    download = released.parent.parent / "download" / "job-application-assistant.zip"
    assert download.is_file() and download.read_bytes() == released.read_bytes()


def test_dry_run_lists_assets_and_checksum(tmp_path):
    p = dry_run(make_repo(tmp_path))
    assert p.returncode == 0, p.stdout
    assert "Assets: " in p.stdout and "job-application-assistant.zip" in p.stdout
    assert re.search(r"SHA-256: [0-9a-f]{64}", p.stdout)


# --- security fixes (v0.2.4) ---
def test_git_ignored_files_inside_skill_never_ship(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "skill" / ".privacy-denylist").write_text("private term\n")
    (repo / "skill" / ".superpowers").mkdir()
    (repo / "skill" / ".superpowers" / "notes.md").write_text("scratch\n")
    p = dry_run(repo)
    assert p.returncode == 0, p.stdout + p.stderr
    names = zip_names(repo / "dist" / f"job-application-assistant-{VERSION}.zip")
    assert not any(".privacy-denylist" in n or ".superpowers" in n for n in names)
