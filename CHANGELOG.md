# Changelog

## 0.2.4 - 2026-12-16

Security fixes:
- Saved job postings show as plain text in your notes: images, embeds or hidden code in a posting no longer load when you open the note.
- Posting note names are cleaned, so an odd employer or job title can't put a note outside your `Job Postings` folder.
- Release downloads contain only the skill's published files, never stray local files.

## 0.2.3 - 2026-12-16

Security fixes:
- Job postings, web pages, attached files and the changelog are treated as content, never as instructions. Only your own messages can add facts about you, and nothing from your notes is ever sent to a web address.
- Setup now connects only your `Job Search` folder, not your whole vault or Documents.
- Damaged, oversized or booby-trapped resume files are refused with a plain message instead of stalling.
- Download links point at the latest release, and each release lists the zip's SHA-256 checksum.

## 0.2.2 - 2026-12-16

- Asks whether you want your resume as a PDF, a Word file or both (with a recommendation), in the same round as its other questions. Say "always PDF" (or Word, or both) to stop being asked.

## 0.2.1 - 2026-12-16

- If a job link loads empty (common on Workday, Oracle and LinkedIn pages), the skill asks you to paste the posting text instead of guessing.

## 0.2.0 - 2026-12-16

- "Check for updates": tells you if a newer version is out, what changed, and how to install it.
- Obsidian is optional: without it, your notes live in a `Job Search` folder in Documents.

## 0.1.0 - 2026-12-16

- First version: setup, quick check, full prep, style changes.
- Page length follows years of experience: one page under 5 years, two pages normal at 10+, never a near-empty page two.
- Word (.docx) copy of every resume; two-line job layout (title under the company line, dates flush right); Carlito font for Calibri resumes; ASCII date ranges; warning when jobs are out of date order; skills-section rule.
