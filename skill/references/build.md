# Building the PDFs

1. Write the content JSON (schema below) to a file in your working folder.
2. Save their style: write the text of `Resume Style.md` to a file next to it (the builder reads the
   yaml block straight from the note).
3. Run `python3 <skill folder>/scripts/build_resume.py content.json style.md "<File name>.pdf" --years <N>`,
   adding `--docx "<File name>.docx"` when they chose Word or both,
   where N is their years of experience from `Profile.md` (`years_experience` plus the time since
   `years_as_of`). Leave `--years` out only if `Profile.md` has no years.
4. Offer the PDF as a download. If the filesystem connection can save PDFs into their notes folder, also
   save it to `Job Search/Job Postings/` and say so.

The builder uses fonts bundled with the skill and checks every font is readable by application
systems. It keeps their font size; it never shrinks text unless you pass `--allow-shrink` (only after
they agree). Output is quiet: one `Pages: …` line and one `ATS_RISKS: …` line. Add `--text` only when
you need to check the reading order.

## Content JSON
```json
{"kind": "resume",
 "profile": {"name": "…", "contact": ["email", "phone", "city, region"], "portfolio": "url or null", "headline": "optional, e.g. Creative Director"},
 "employer": "…",
 "sections": [
   {"id": "summary", "title": "Summary", "type": "paragraph", "text": "…"},
   {"id": "skills", "title": "Skills", "type": "labeled", "items": [["Label", "a, b, c"]]},
   {"id": "experience", "title": "Experience", "type": "entries", "entries": [{"org": "", "title": "", "location": "", "dates": "", "bullets": [""]}]},
   {"id": "education", "title": "Education", "type": "lines", "lines": [""]},
   {"id": "certifications", "title": "Licenses & Certifications", "type": "list", "items": [""]}]}
```
Section `type` is one of paragraph, labeled, entries, lines, list. Use their own section titles and
ids for anything else (e.g. `{"id": "awards", "title": "Awards", "type": "list", ...}`). Every role
in `Master Resume.md` appears; older or less relevant roles get fewer bullets, never removal (a
missing role looks like a gap). Empty fields are fine: the builder drops them cleanly.

Cover letter:
```json
{"kind": "letter", "profile": {…}, "employer": "…", "date": "Month D, YYYY", "salutation": "Dear … ,",
 "paragraphs": ["…", "…"], "closing": "Sincerely,"}
```

## PDF or Word
Hand over what they chose in F3 (or their saved `output_format`). The builder always makes the PDF,
because it measures the page fit; with `--docx` it also writes a Word copy with the same content
(one column, no tables, contact details in the body, dates on a right tab stop, their font name).
If they chose Word only, build the PDF in your working folder and offer just the Word file. Your
recommendation when asked: the posting's format first; otherwise Word for online application forms
(Taleo and iCIMS read Word most reliably) and PDF for email or portals that say PDF. Word sets its own page count: ask them to open it once and
check it ends where the PDF does. A cover letter gets the PDF only unless they ask.

## Content rules that application systems rely on
- **Skills section = searchable terms** from the posting that they really have (tools, systems,
  methods, licenses), with the acronym spelled out once ("Real-Time Management (RTM)"). Results and
  rankings ("Top 3 advisor", "exceeds targets") go in bullets, not skills: parsers file the skills
  section as a skill list.
- **Newest first** within each section. The builder prints `DATE_ORDER: ...` when an entry is listed
  after one that started earlier: reorder, unless they deliberately grouped (e.g. relevant
  experience first); say which you did.
- **Dates:** one format throughout, "Mon YYYY - Mon YYYY" or "YYYY - YYYY". The builder writes date
  ranges with a plain hyphen (strict parsers mis-read en and em dashes).

## What the exit codes mean
- **Exit 0:** done. Read `ATS_RISKS` and `PAGE_SUGGESTION` and make suggestions per
  `references/styles.md`. On a two-page resume, `LAST_PAGE_FILL` under 0.33 means page two is
  mostly empty: cut back to one page (below) instead of sending a near-empty second page.
- **Exit 2:** it doesn't fit `max_pages` at their size. A one-page style also prints
  `FITS_ON_TWO_PAGES: yes|no`, and with `--years` a `PAGE_SUGGESTION`. If it says `two-pages`, offer
  that first (see "Page length" in `references/styles.md`) instead of cutting strong bullets.
  Otherwise cut in this order, then rebuild once:
  1. older or least relevant roles down to one bullet; 2. the weakest bullet in each remaining role;
  3. tighten wording or merge two related bullets; 4. drop a projects or extra section that carries no
  requirement. Never cut a fact by making it vaguer. If it still doesn't fit, or cutting would lose a
  strong bullet, use the `FITS_AT_SMALLER` line to offer smaller text (the `smaller-font` suggestion).
  `SIDEBAR_OVERFLOW: <ids>` means the sidebar is too full: trim those sections, or with their OK move
  one of them to the main column (remove it from `sidebar_sections` for this build).
- **Exit 3:** a font isn't readable by application systems. Stop: don't send that PDF. Rebuild with
  `font: helvetica` in the style file for this build, and tell them the font was swapped.
- **Exit 4:** the content or style is invalid; the message names the key. Fix the JSON, or fix that
  line in the style note (tell them if you removed a key they added by hand, e.g. an unknown
  `colour:`), and rebuild.

## File names
`<last_name>_Resume_<Employer>.pdf` and `<last_name>_CoverLetter_<Employer>.pdf`, with spaces and
punctuation removed (`Okafor_Resume_StantecInc.pdf`). `last_name` comes from `Profile.md`. If they
already have a file for that employer for a different role, add a short role word
(`Okafor_Resume_Stantec_PM.pdf`). A one-column copy made from a suggestion adds `_OneColumn`.
