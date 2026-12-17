# Resume styles

The PDF always follows the style saved in `Resume Style.md` (the yaml block). Change it only when
they say yes. Show changes as a short plain-words summary, never as YAML.

## Fields
| Field | Values | Meaning |
|---|---|---|
| `base` | classic, modern, compact, custom | the preset this style started from |
| `columns` | 1, 2 | one column, or a sidebar plus a main column |
| `sidebar_side` | left, right | which side the sidebar sits on (2 columns only) |
| `sidebar_width` | 0.25–0.40 | sidebar share of the page width |
| `sidebar_sections` | list of section ids | what goes in the sidebar, e.g. skills, education, certifications |
| `page_size` | letter, a4 | US/Canada letter or A4 |
| `max_pages` | 1, 2 | page limit |
| `font` | liberation-sans, liberation-serif, carlito, helvetica | sans-serif (Arial-like), serif (Times-like), Calibri-like, or the plain fallback |
| `size_body` | 9.0–12.0 | body text size in points |
| `heading_style` | caps-rule, bold, small-caps, colored | CAPS with a line under / bold / small caps / coloured bold |
| `accent_color` | #RRGGBB | heading and divider colour |
| `section_order` | list of section ids | the order sections appear in |
| `show_summary` | true, false | include the summary at the top |
| `skills_layout` | labeled-lines, comma-list, none | "Label: items" lines / one list / no skills section |
| `date_position` | inline-right, own-line, left-column | dates at the end of the job line / on their own line / in a left column |
| `entry_layout` | one-line, two-line | "Company \| Title \| Place \| Dates" on one line / company and place with dates flush right, then the title on the next line |
| `output_format` | ask, pdf, docx, both | ask before each build, or always hand over that file type |
| `bullet_char` | one character | the bullet symbol |
| `contact_layout` | one-line, two-line | contact details on one line, or portfolio on a second line |
| `declined` | list of suggestion ids | suggestions they said no to; never make them again |

Section ids are whatever the content uses: summary, skills, experience, education, certifications,
projects, or their own (e.g. `clinical`, `portfolio`, `awards`). Section titles come from their resume.

## Built-in styles
- **classic:** one column, sans-serif 10.5pt, CAPS headings with a line, dates at the end of the job
  line. Exact values: every field at its default (`heading_style: caps-rule`, `accent_color: #000000`,
  `size_body: 10.5`, `skills_layout: labeled-lines`, `contact_layout: one-line`).
- **modern:** navy coloured headings and the portfolio link on its own line. Exact values:
  `heading_style: colored`, `accent_color: #1F4E79`, `contact_layout: two-line`.
- **compact:** smaller text, bold headings, skills as one list; fits more on a page. Exact values:
  `size_body: 9.75`, `heading_style: bold`, `skills_layout: comma-list`.

The yaml block in `Resume Style.md` lists every field, so a preset's values only apply when you write
them: switching preset means setting `base` **and** each of that preset's exact values above (and, for
classic, resetting those fields to the defaults). `accent_color` only shows with
`heading_style: colored` and on the column divider.

## From facts to a style (setup, "make it look like this")
Start from classic, then set each field from `inspect_resume.py` facts:
- `columns`: `column_hint.columns`. If 2, `sidebar_side` = `column_hint.side_of_narrow` (default left);
  `sidebar_sections` = the sections whose `heading_lines` have `side` equal to the narrow side (each
  heading line has `side`: full, left or right, and `x0`). Width 0.30 unless obviously wider.
- `font`: the top font's `name`: Calibri → carlito (same letter widths, so their length and line
  breaks carry over); otherwise its `family` (serif → liberation-serif, sans → liberation-sans).
- `size_body`: `body_size`, clamped to 9.0–12.0.
- `heading_style` and `accent_color`: from `heading_lines`. A non-black colour on headings → `colored`
  with that colour. All caps with no colour → caps-rule (or small-caps if smaller than body text).
  Bold and not caps → bold.
- `date_position`: `date_hint` (unknown → inline-right, and say so in the summary).
- `entry_layout`: `entry_hint` (two-line when their title sits on its own line under the company
  line; unknown → one-line).
- `section_order` and titles: the order of their headings.
- `page_size`: `page_size` (other → from their country). `max_pages`: their page count (`pages`), at
  most 2 (follow their resume first; "Page length" below says when to suggest a change).
  If `pages` is null (some Word files), decide from years and length: under 5 years → 1; 5-9 years → 2 if their
  resume text runs past about 750 words, else 1; 10+ years → 2 past about 600 words, else 1;
  years unknown → 2 past about 700 words.
- `contact_layout`: two-line if their contact block is two lines or has a portfolio line.
Anything you set without a fact behind it, say in the summary ("I couldn't tell where your dates sit,
so I put them at the end of each job line").

## Page length
Use their years of experience (`Profile.md`), not a fixed rule. Recruiter studies agree on bands:
- **Under 5 years:** one page. Two pages reads as padding at this stage. If they're on two, suggest
  `one-page` once; if one page overflows, cut (never offer a second page).
- **5-9 years:** one page by default. A second page is fine when the posting is senior (lead,
  manager, principal, 8+ years asked) or when fitting on one page would cut strong, relevant bullets.
- **10+ years:** two pages is normal and often preferred. One page is still fine if it fits without
  cutting what the posting asks for (a creative portfolio often does the persuading).
- **Never three pages.** Page two must earn its place: a recruiter reads it only if page one is
  strong, so the best material stays on page one, and a page two that's under a third full
  (`LAST_PAGE_FILL` < 0.33) gets cut back to one page.
The builder applies this when you pass `--years`: `PAGE_SUGGESTION: two-pages` (5+ years, one-page
style, overflowed, fits on two), `one-page` (under 5 years on a two-page style) or `none`.

## Suggestions after a build (F6 and setup)
Only when one would help, one or two sentences each, at most one per id, and never an id listed in
`declined`. The builder prints `ATS_RISKS: <ids>` and, when it didn't fit, `FITS_AT_SMALLER: <pt>`.
- `two-columns`: "Some online application systems read two-column resumes out of order. Your
  two-column version is great for emailing; want a one-column copy for online portals too?"
- `dates-left-column`: "Dates in a separate left column can get attached to the wrong job by
  application systems. Want them at the end of each job line instead?"
- `portfolio-missing`: their field is creative (design, art, writing, photography, architecture,
  marketing) and `Profile.md` has no portfolio: "Creative roles usually expect a portfolio link.
  Want to add yours?"
- `smaller-font`: the builder printed `FITS_AT_SMALLER: <pt>` and you'd otherwise cut a strong
  bullet: "It fits on one page at <pt>pt instead of <size>pt. Smaller text, or should I cut
  <bullet>?" If yes, rebuild with `--allow-shrink` (do not change `size_body` unless they want that
  every time).
- `two-pages`: the builder printed `PAGE_SUGGESTION: two-pages`: "With <N> years of experience, a
  second page is normal, and it would keep <strong bullet or role>. Two pages, or should I cut to
  one?" If yes, build with `max_pages: 2` for this resume; set it in their style only if they want
  two pages from now on.
- `one-page`: the builder printed `PAGE_SUGGESTION: one-page`: "At <N> years, one page usually
  works better: recruiters expect it early in a career. Want me to tighten it to one page?"
If they say yes: build the alternative as an extra file (e.g. `..._OneColumn.pdf`) without changing
their saved style, unless they ask to keep it ("use this from now on"), then save it and show the summary.
If they say no: add the id to `declined` in `Resume Style.md`.

## Changing style on request
- "Use the <classic|modern|compact> style": set `base` and that preset's values, keep their section
  order and titles, show the summary, save on yes.
- "Make it look like this" + a sample: run `inspect_resume.py` on the sample, map facts as above,
  show the summary, save on yes.
- Specific asks ("two pages is fine", "serif font", "move skills to the right"): change that field,
  confirm in one line, save.
Offer to rebuild the last resume with the new style.
