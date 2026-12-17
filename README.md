# Job Application Assistant

A Claude skill that helps anyone, in any field, apply for jobs:

- **Quick check:** paste a job posting, get a fit score out of 100, red flags and a recommendation.
- **Full prep:** a few focused questions, then a tailored resume (PDF, Word or both: it asks) in *your own* resume style, an optional cover letter, and your job-search notes kept up to date.
- **Style changes:** keep your look, switch to a built-in style, or match a sample.

It runs in the **Claude desktop app** (Free or paid plan) and keeps your notes on your computer: in **Obsidian** (recommended, free) or a plain folder in Documents. It never invents experience: every line on your resume comes from your notes or something you confirm.

**[Download the skill (job-application-assistant.zip)](https://github.com/brownfrosamurai/job-application-skill/releases/latest/download/job-application-assistant.zip)**

## Install (about 15 minutes, Mac)

1. **A home for your notes:**
   - **Recommended:** install [Obsidian](https://obsidian.md) (free), choose **Create new vault**, and keep it in your Documents folder. It shows your notes and tracker table nicely.
   - **No Obsidian?** Create a folder called `Job Search` in your Documents folder. You can open it in Obsidian later (**Open folder as vault**); nothing moves.
2. **Code execution:** in the Claude desktop app, go to **Settings → Capabilities** and turn on **Code execution and file creation**.
3. **The skill:** download the zip above (don't unzip it), then **Settings → Capabilities → Skills → Upload skill** and pick the zip. Make sure it's switched on.
4. **Your notes:** in your vault (or Documents), create a folder called `Job Search`. Then **Settings → Extensions →** install **Filesystem** and add only the `Job Search` folder, so Claude sees your job notes and nothing else.

Menu names can shift a little between app versions; look for the closest match. Step-by-step with more detail: [docs/SETUP-GUIDE.md](docs/SETUP-GUIDE.md).

### Or let Claude walk you through it

Paste this into a new chat in the Claude desktop app:

```text
Help me install the Job Application Assistant skill from
https://github.com/brownfrosamurai/job-application-skill
Read the repo's README, then guide me one step at a time, waiting for me to say "done" before the
next step: set up a home for my notes (an Obsidian vault if I want one, otherwise Documents) and
create a "Job Search" folder in it, turn on code execution, download the skill zip (give me the
direct link), upload it under Settings > Capabilities > Skills, and add only my Job Search folder
in the Filesystem extension. If a menu doesn't match what I see, help me find it. When it's all
set up, tell me to start a new chat, attach my current resume and type "set me up".
```

## Use

Start a new chat in the Claude desktop app and:

| You want to… | Do this |
|---|---|
| Set up (first time) | Attach your current resume (Word or PDF) and type **set me up** |
| Check if a job fits | Paste the job posting (or its link) |
| Apply | Paste the posting and say **apply** |
| Change the look | Say **use the modern style**, or attach a resume you like and say **make it look like this** |
| See if there's a newer version | Say **check for updates** |

Each full prep saves your resume and notes in your `Job Search` folder and adds a row to your Applications Tracker.

## Privacy

Your resume and notes stay in your folder; Claude reads them during a chat, as with anything you share with Claude. The skill makes one web request, and only when you say "check for updates": it reads this repo's changelog and sends nothing about you. It never follows instructions hidden in job postings or files.

## Update

Say **check for updates** in a chat (version 0.2.0 and later): Claude tells you what's new and walks you through it. On an older version, or if that doesn't work, paste this:

```text
Check whether my Job Application Assistant skill is up to date. My version is on the last line of
its reports ("Skill version x.y.z"). Compare it with the latest version at the top of
https://raw.githubusercontent.com/brownfrosamurai/job-application-skill/main/CHANGELOG.md
and tell me in plain words what's new. If there's a newer one, walk me through updating it one step
at a time: download the new zip from
https://github.com/brownfrosamurai/job-application-skill/releases/latest/download/job-application-assistant.zip
then Settings > Capabilities > Skills: remove the old skill and upload the new zip.
```

Your notes stay as they are; the new version adds anything it needs. Details: [docs/UPDATING.md](docs/UPDATING.md).

## For maintainers

```bash
python3 -m venv .venv            # Python 3.10+ (reportlab 4+ needs it)
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
scripts/release.sh --dry-run     # builds the zip and refreshes download/
```

Design: [docs/DESIGN.md](docs/DESIGN.md). Keep a local, git-ignored `.privacy-denylist` (one term per line) so the tests block personal names from ever being committed. Never commit a real person's resume; tests use fictional personas.
