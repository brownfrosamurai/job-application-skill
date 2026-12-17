# Setup

Goal: their `Job Search` notes exist, filled in from their current resume, with a style they've
confirmed. Re-runnable: running it again updates notes, never deletes anything.

## 1. Get the resume
Ask them to attach their current resume (Word or PDF) if they haven't. Pasted text works too, but
then the style can't be read; go to step 4's preset choice.

## 2. Read it
Run `python3 <skill folder>/scripts/inspect_resume.py <attached file>`. It prints JSON facts:
`readable`, `reason`, `text`, `page_size`, `pages` (for Word files, the count Word saved, or null when it can't be trusted), `fonts`, `body_size`,
`colors`, `heading_lines`, `column_hint`, `date_hint`, `entry_hint`. For two-column PDFs the text comes column by
column (header, then each column), so roles and bullets stay in order. If `readable` is false, tell them the reason in plain words ("this PDF is
a scanned image, so I can't read its text") and ask for the Word version or another export. If they
have none, ask them to paste the text and continue with presets.

## 3. Create the notes
Ask them to connect only the `Job Search` folder (inside their vault for Obsidian users, in Documents
otherwise), not the whole vault or Documents: Claude then sees just their job notes.
Obsidian is the preferred home (it shows the notes and tracker table nicely); a plain
`Documents/Job Search` folder is the fallback. Decide from the folder(s) you can access:
- **Named `Job Search`:** write the notes directly into it.
- **An Obsidian vault** (it contains a `.obsidian` folder): create `Job Search/` inside it.
- **Their Documents folder:** ask once: "Do you use Obsidian? It makes these notes easier to read.
  If yes, connect your vault folder instead. If not, I'll make a `Job Search` folder here." On no,
  create `Documents/Job Search` and suggest they connect only that folder next time (Claude then
  sees just their job notes, not all their documents).
- **Another folder you can't place:** ask whether it's their Obsidian vault; if not, use the
  Documents fallback above.
If they don't use Obsidian, add one line at the end of setup: "Want nicer reading later? Install
Obsidian (free) and choose **Open folder as vault** on your Job Search folder. Nothing moves."
Copy each note from `assets/vault-template/Job Search/` that doesn't exist yet. Never overwrite an
existing note: fill in its empty parts instead.

Fill them from the resume text:
- `Profile.md`: name, `last_name` (the whole name for people who use one name), email, phone,
  location, portfolio, linkedin, field, `years_experience` with `years_as_of` = today, and every
  license or certification. `country` decides the page size (US and Canada letter, elsewhere A4)
  unless their resume says otherwise.
- `Master Resume.md`: every role as `### <Org> — <Title> (<dates>)` with its bullets, word for word
  apart from fixing obvious typos; education; licenses and certifications; projects.
Then ask only what the resume doesn't show, **at most 6 questions in one round**: target roles,
anything to never mention, work authorization if they want it used, missing dates, and whether
they're open to relocating. Leave unknowns empty; never guess.

## 4. Propose a style, always confirm
Map the facts to style fields using `references/styles.md` ("From facts to a style"). Show a short
summary in plain words, for example:

> Your resume: two columns with a narrow left sidebar (skills, education, certifications), navy
> section headings, a clean sans-serif font at about 10.5pt, dates at the end of each job line,
> one page, US letter. I'll match that. Fonts become one of two families (sans or serif), and photos,
> icons and background colours aren't reproduced. Does that look right?

- If `readable` was false, or `column_hint`/`date_hint` were unclear, or they pasted text: describe
  the three built-in styles in one line each (classic, modern, compact; see `references/styles.md`)
  and ask them to pick one or describe their look. Never fall back to a style silently.
- Save the confirmed style as the yaml block in `Resume Style.md`, with a one-paragraph
  `## Description` in plain words.
- If their style carries a risk listed in `references/styles.md` (`two-columns`,
  `dates-left-column`), mention it once here in one sentence, and say you'll keep their style unless
  they want the safer version.

## 5. Finish
Build a quick test PDF from `Master Resume.md` with their style (`references/build.md`) so they can
see it, and tell them what to say next:
- paste a job posting for a quick check,
- "apply" or "tailor my resume" for full prep,
- "use the modern style" or "make it look like this" to change the look.
End with `Skill version <x.y.z>`.
