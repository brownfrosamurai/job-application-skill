# Job Application Assistant: design

Status: approved 2026-12-16 (sanitized copy for the repo)

## Intent

The maintainer has a personal job application skill that scores a job posting against a record, asks a
few gap questions, rewrites a resume truthfully, builds a one-page PDF and keeps an Obsidian job-search
vault up to date. It was hard-wired to one person: their profile, their vault paths, their years and
domains, and scoring tuned for software roles.

This is the general version: anyone can use it for any job. The first users are non-technical people in
creative and environmental fields. It lives in a GitHub repo and is improved over time; users install it
from the repo's Releases.

## Goals

- One skill that works for any field and any person, with nothing personal built into it.
- Runs in the **Claude desktop app** on a computer (both users' setup), reading and writing the user's
  own **Obsidian vault** through the app's filesystem extension.
- Keeps what makes the original skill's skill good: never fabricate, quick triage vs full prep, focused gap
  questions, honest scoring, before/after bullet rewrites, a tailored resume PDF, an optional cover
  letter, a tracker that stays current, and confirmed facts saved so nobody gets asked twice.
- **Adapts to each person's existing resume style**, and switches to a new style when asked.
- Easy for the maintainer to improve and re-release, and easy for non-technical users to update.

## Non-goals

- **Run recording or telemetry.** Decided out: the Claude app has no hooks.
- Phone or browser (claude.ai web) use. Desktop app only.
- Claude Code support. It may work there, but it isn't designed or tested for it.
- Replacing the original personal skill. His stays as it is.
- Pixel-perfect copies of fancy resume designs, or editing the user's own Word file in place
  (option B, rejected below).
- Job searching, auto-applying or filling in application forms.

## Anti-goals (a failure even if it technically works)

- Any invented fact, number, title, license or date on a resume. Same rule as the original skill's skill.
- Personal data (resumes, names, phone numbers) in the GitHub repo, including in test cases.
- Silently overwriting the user's notes, or changing their tracker statuses.
- A setup that a non-technical person can't finish with a one-page guide.
- Tech assumptions leaking into other fields, e.g. asking a nurse about "stack" or penalising a
  teacher for no GitHub.
- Forcing a style that hurts their chances with applicant tracking systems (ATS) without telling them, or
  silently "fixing" their style against their wishes.

## Constraints

- **Claude desktop app with skills and code execution turned on.** Skills are uploaded as a zip in the
  app's skills settings (Settings → Capabilities or Customize → Skills; the guide must use the current location).
- **One user is on Free, one on Pro.** Skills and code execution work on Free, but Free usage limits are
  tight, so full prep must be lean: load reference files only when a step needs them, search the fact bank
  and tracker instead of reading them whole, build the PDF once and rebuild only on overflow. If a
  Free run still hits the limit, the guide says to start a new chat and continue with "continue prep for
  <employer>": the posting note and tracker row written at the start of full prep make that possible.
- **Both users are on Mac.** Guides, screenshots and release tests are Mac-only in v1. Code (the PDF builder) runs in Claude's sandbox, not on the user's machine.
- **Vault access via the desktop filesystem extension.** It reads and writes text files in folders the
  user allows. Assume it does **not** reliably move binary files, so the PDF is downloaded from the
  chat, not written into the vault.
- **No automatic updates.** Users re-download and re-upload the zip, so the skill must say its version.
- **The sandbox has no Arial.** Fonts the builder needs ship inside the skill zip. Keep the zip small.
- The skill can't remember anything between chats except what's in the vault.

## Approaches considered

**How the skill adapts to different people and fields**
1. **One skill, everything personal in the vault (chosen).** Identical skill for everyone; each vault
   holds a `Profile.md` with that person's facts. Scoring reads the must-haves from each job posting
   instead of assuming a field. A setup mode builds the vault from their current resume. One thing to
   maintain; every fix reaches everyone.
2. Option 1 plus per-field guides (healthcare, education, trades, office, tech). Better field norms, but
   more files to keep current. **Deferred:** can be added later without rework (see Later).
3. A copy per person with their details built in. Rejected: double maintenance and personal data in the repo.

**Where personal data lives** (in the Claude app)
- Claude Project per person with the resume as project knowledge. Rejected once both users confirmed
  computers: needs manual paste-backs and has no real tracker.
- Attach the resume each time. Rejected: nothing carries over.
- **Obsidian vault + desktop filesystem extension (chosen):** works like the original skill's setup and the skill
  writes back on its own. Cost: desktop-only, a one-time setup.

**Resume style**
- **A. Style note + configurable builder (chosen).** Setup describes their resume's look in a vault
  note; the builder reproduces it closely; built-in styles and "make it look like this sample" cover switching.
- B. Edit their actual Word file in place. Rejected: fragile with tables, text boxes and columns, needs
  the file attached every time, and doesn't help with switching styles.

## Design

### What the user gets

- **Setup** (once): "set me up" plus their current resume attached (PDF, Word or pasted text).
  The skill fills in their vault: profile, master resume, fact bank and resume style. It asks only what it can't read
  from the resume. Re-runnable to refresh.
- **Quick check** (default when they paste a job posting): fit score out of 100, what the employer is
  really after, red flags, hard blockers, and a call (apply / apply and address the gap / get a
  referral first / skip). Writes nothing.
- **Full prep** ("apply", "tailor", "prep"): the full workflow below, ending in a resume PDF, an optional cover
  letter, a tracker row and saved facts.
- **Style change** ("use the modern style", "make it look like this" + sample, "two pages is fine"):
  updates the style note, optionally rebuilds the last resume.

### Repo layout

```
job-application-skill/            (GitHub repo, the original skill's)
  skill/                            → zipped as the uploadable skill
    SKILL.md                        modes, rules, paths (frontmatter: name, description, version)
    references/
      setup.md                      setup interview + how to read a resume into the vault
      scoring.md                    field-neutral rubric (below)
      vault.md                      write-back rules
      styles.md                     style note schema + built-in styles + ATS warnings
      build.md                      content JSON schema, overflow rules, file names
      cover_letter.md
    scripts/build_resume.py         generalized from the original skill's builder
    assets/fonts/                   embeddable fonts (Liberation Sans as default, plus one or two more, all redistributable)
    assets/styles/                  built-in style presets (classic, modern, compact)
  vault-template/                   → zipped as the starter vault
    Job Search/ (structure below)
  docs/
    SETUP-GUIDE.md                  one page, screenshots, for non-technical users
    UPDATING.md                     how to update in 3 steps
    specs/ (this doc)
  tests/                            fictional personas only (below)
  CHANGELOG.md
  scripts/release.sh                builds the two zips, attached to a GitHub Release
```

Users never download the repo itself. They download one file from the latest GitHub **Release**:
the skill zip. The vault template ships inside the skill (`assets/vault-template/`) and setup creates
the notes, so there is no separate starter-vault download. (Changed after eng review, 2026-12-16.)

### Vault template (`Job Search/` inside their Obsidian vault)

| Note | Role (the original skill's equivalent) |
|---|---|
| `Profile.md` | name, contact line, location, country / page size (Letter or A4), field, target roles, years of experience as of a date, licenses/certifications, work authorization if they want it used, things to never mention. Replaces `profile.json` + the "fixed facts" in the original skill's scoring |
| `Master Resume.md` | their full, curated record: every role with dates, education, certifications |
| `Fact Bank.md` | confirmed facts by role, appended over time (Bullet Bank) |
| `Resume Style.md` | the current style (schema below) |
| `Applications Tracker.md` | one table, same columns as the original skill's |
| `Job Postings/` | one note per posting (Job descriptions) |
| `Stories.md` | optional interview stories stubs (STAR file) |
| `Start Here.md` | what each note is, how to talk to the skill |

No contacts, leads or company research notes in v1.

**Finding the vault:** the skill looks for `Profile.md` at the root of each folder the extension
exposes, then in `Job Search/` one level down; the guide tells users to allow the whole vault folder. If it finds none, it tells the user to run setup. If it finds several, it asks which one.

### Field-neutral scoring

Same structure as the original skill's rubric so scores stay comparable for one person over time:

| Component | Points |
|---|---|
| Required qualifications | 40 |
| Experience level and scope | 20 |
| Industry / setting match | 15 |
| Preferred qualifications | 10 |
| What the employer is really after (3 traits) | 15 |

Changes from the original skill's version:
- "Skills / stack" becomes **required qualifications**: whatever the posting requires: skills, tools,
  **licenses and certifications**, languages, physical requirements, schedule/shift availability,
  driver's licence.
- Years and level come from `Profile.md`, never hard-coded.
- Hard caps generalized: a **required license, certification or registration they don't hold** → max
  60 and named as a blocker (it's usually legally required, not a preference); a required core skill
  with zero evidence → max 65; a stated minimum 3+ years above theirs → max 60; location or schedule they
  can't meet → "blocker", score anyway.
- Domain tiers reworded for any field (same setting and same work / same one of the two / different
  setting but the work transfers / never touched).
- Seniority deductions: keep the generic ones (formal people management, minimum years); drop
  tech-specific ones (on-call, cross-team technical direction).
- Evidence levels unchanged: full for a bullet showing it or a fact confirmed in chat, half for
  summary/skills-only, none otherwise.
- Target remains 80 after rewrite; same iteration limits and honest-ceiling stop.

### Full prep workflow

Same steps as the original skill's F1 to F8, with these changes:
- At the start of full prep, the posting note and a tracker row (Next Action `Prep in progress`) are written
  first, so a run cut short by usage limits can resume in a new chat.
- F1 reads `Profile.md`, `Master Resume.md`, `Resume Style.md` whole and searches `Fact Bank.md`
  for the posting's key terms; the tracker is searched for the employer name.
- F3 questions use plain, field-appropriate language, max 4, one round.
- F6 builds with the **style note** (below); the PDF is offered as a download in the chat.
- F7 write-backs: posting note, tracker row, new facts → `Fact Bank.md` (+ `Stories.md` stub when
  story-shaped). Never edit `Master Resume.md` without asking. Same no-overwrite, never-touch-status
  rules as the original skill's `vault.md`.
- F8 report: the original skill's template minus tech wording, plus one line: `Skill version <x.y.z>`.
- File names: `<LastName>_Resume_<Employer>.pdf` / `<LastName>_CoverLetter_<Employer>.pdf`, last name from Profile.

### Resume style (approach A)

`Resume Style.md` holds a small YAML block the builder reads, plus a plain-English description:

```yaml
base: classic            # classic | modern | compact | custom
columns: 1               # 1 or 2 (2 triggers an ATS warning)
page_size: letter        # letter | a4 (from Profile country by default)
max_pages: 1             # 1 or 2
font: liberation-sans    # one of the bundled fonts (Arial-compatible)
size_body: 10.5
heading_style: caps-rule # caps-rule | bold | small-caps | colored
accent_color: "#000000"
section_order: [summary, skills, experience, education, certifications, projects]
show_summary: true
skills_layout: labeled-lines   # labeled-lines | comma-list | none
date_position: inline-right    # inline-right | own-line | left-column
bullet_char: "•"
contact_layout: one-line       # one-line | two-line
```

- **Current resumes are Word (.docx) and PDF.** Setup must read both: from .docx, the fonts, sizes, section
  order, tables/columns and heading formatting in the file itself; from PDF, text plus positions to
  infer columns and date placement. Both test personas get one of each format.
- **Setup** fills it by studying the attached resume. If the layout can't be read (a designed or
  scanned PDF, e.g. from Canva or InDesign), it does **not** silently fall back: it shows the built-in
  styles as short descriptions, asks them to pick one or describe their current look, and saves that.
- **Two columns are a v1 priority**, not an edge case: the first users include a creative director,
  whose resume is likely designed. Options built first: `columns`, `accent_color`, `heading_style`,
  `section_order`, `date_position`, `contact_layout`, and a **portfolio link** shown prominently in the contact line.
- **Their style first, suggestions after.** The generated PDF always follows the style of the resume
  they attached at setup (or the style they last chose). After building it, the skill suggests a change
  only when one would help, e.g. two columns that tracking systems may misread, a missing portfolio
  link, or a page limit that cut strong content. It gives the reason in a line or two and asks. It
  builds a different version only if they say yes, and saves the new style only if they ask to keep it.
- **Built-in styles** ship in `assets/styles/` as complete presets.
- **"Make it look like this"** with a sample: same study as setup, user confirms the summary
  before it's saved.
- Section names follow their field (e.g. "Licensure", "Clinical Experience"). `section_order` takes custom names.
- **ATS check:** when a style choice is risky (two columns, contact info in a header, unusual fonts),
  the suggestion above says so once, plainly, after the PDF is built. It does not repeat the same
  suggestion on later runs if they declined; the decline is stored in the style YAML's `declined` list.
- **No silent shrinking:** the builder keeps their font size; if content doesn't fit, Claude cuts per the
  overflow rules and offers a smaller size as a suggestion.
- **Setup always confirms the style:** the inspector reports layout facts, Claude proposes the style,
  the user confirms a short summary. Setup says plainly what "close" means (two font families; no photos,
  icons or background fills). The builder still enforces
  embedded fonts with readable text (exit 3, as now).
- Overflow handling as in the original skill's `build.md`, respecting `max_pages`.

### Updates and versions

- `SKILL.md` frontmatter carries `version`; the maintainer bumps it and adds a `CHANGELOG.md` line per release.
- Every report ends with the version, so when a user shares a result, the maintainer knows what they ran.
- If the vault template changes shape, the skill must handle older vaults: add missing notes or
  sections on the next run and say what it added. It never deletes or renames user notes.
- Updating = download the new skill zip from the latest Release → in Settings, replace the old one.
  `UPDATING.md` covers it with screenshots.

### Testing (before each release)

- Fictional personas only, in `tests/`. First two mirror the real users' fields: a **creative
  director** (two-column designed resume, portfolio link, agency vs in-house postings) and an
  **environmental project manager** (certifications such as PMP or a regional environmental
  professional designation, regulatory/permitting work, a posting that requires a registration they lack).
  Then one or two outside both (e.g. a registered nurse) to catch field assumptions. Each has a made-up
  resume in a different style and 2 postings (one good fit, one with a hard blocker).
- Checks per run, as grader notes like the original skill's evals: no fabricated claim, score shown with component
  math, blocker named, style matches the persona's resume, one/two-page limit held, tracker gained exactly
  one row, nothing personal outside the vault.
- Run manually in the desktop app before each Release; no automated harness in v1.

## Decided by the maintainer

- Anyone-can-use skill; first users are non-technical.
- GitHub repo, improved over time.
- No run recording.
- Claude desktop app on a computer; each user has an Obsidian vault.
- Approach 1 (one skill, personal data in vault), field guides possibly later.
- Resume style: approach A, with switching on request.
- Keep the tracker.
- Users: one on Claude Pro, one on Free; both on Mac; current resumes in Word and PDF. Fields: creative director, environmental project manager.
- The generated PDF follows the style of their attached resume; the skill then suggests a change
  if one would help, and builds a different version only on their yes.

## Calls made during design (the maintainer can override)

- Release zips via GitHub Releases rather than "download the repo".
- Repo can be public since it contains no personal data; private works too if he adds them as
  collaborators (they'd then need GitHub accounts).
- PDF output only in v1; Word output deferred (see Later).
- Lean-run rules and resume-in-new-chat for the Free user; Mac-only guides.
- Two-column, designed-resume handling and the portfolio link in v1.
- Skill name `job-application-assistant`, distinct from the original skill's own `job-application-prep` so both can
  be installed side by side.
- Default font Liberation Sans (Arial-metric, OFL): resume checkers flagged Carlito in earlier runs . Base-14 Helvetica stays as the fallback.
- Writing rules (banned words and shapes, no bold in bullets) carry over unchanged.
- No contacts/leads/research notes in v1.

## Left to the builder

- Exact wording of SKILL.md and references; how much of the original skill's text to reuse.
- Which extra redistributable fonts to bundle (license must allow redistribution).
- How the builder implements each style option; reasonable defaults for anything a resume doesn't show.
- How the skill extracts text from an attached PDF/Word resume in the sandbox.
- Persona content and posting texts for tests.
- Release script details.

## Later (not v1)

- Field guides (approach 2).
- Word (.docx) output for portals that require it.
- LinkedIn profile rewrite, interview prep from the posting.
