# Job Application Assistant

A Claude skill that helps anyone, in any field, apply for jobs:

- **Quick check:** paste a job posting, get a fit score out of 100, red flags and a recommendation.
- **Full prep:** a few focused questions, then a tailored one-page resume PDF in *your own* resume style, an optional cover letter, and your job-search notes kept up to date.
- **Style changes:** keep your look, switch to a built-in style, or match a sample.

It runs in the **Claude desktop app** and keeps your notes in an **Obsidian** vault on your computer.

- New here? Follow [docs/SETUP-GUIDE.md](docs/SETUP-GUIDE.md).
- Updating? See [docs/UPDATING.md](docs/UPDATING.md).
- Download the latest `job-application-assistant-<version>.zip` from this repo's Releases page.

It never invents experience: every line on your resume comes from your own notes or something you confirm.

## For maintainers

```bash
python3 -m venv .venv   # Python 3.10+ (reportlab 4+ needs it) && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
scripts/release.sh --dry-run
```

Design: [docs/DESIGN.md](docs/DESIGN.md). Keep a local, git-ignored `.privacy-denylist` (one term per line) so the tests block personal names from ever being committed.
