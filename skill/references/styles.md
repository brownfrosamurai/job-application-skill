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
| `font` | liberation-sans, liberation-serif, helvetica | sans-serif (Arial-like), serif (Times-like), or the plain fallback |
| `size_body` | 9.0–12.0 | body text size in points |
| `heading_style` | caps-rule, bold, small-caps, colored | CAPS with a line under / bold / small caps / coloured bold |
| `accent_color` | #RRGGBB | heading and divider colour |
| `section_order` | list of section ids | the order sections appear in |
| `show_summary` | true, false | include the summary at the top |
| `skills_layout` | labeled-lines, comma-list, none | "Label: items" lines / one list / no skills section |
| `date_position` | inline-right, own-line, left-column | dates at the end of the job line / on their own line / in a left column |
| `bullet_char` | one character | the bullet symbol |
| `contact_layout` | one-line, two-line | contact details on one line, or portfolio on a second line |
| `declined` | list of suggestion ids | suggestions they said no to; never make them again |

Section ids are whatever the content uses: summary, skills, experience, education, certifications,
projects, or their own (e.g. `clinical`, `portfolio`, `awards`). Section titles come from their resume.

## Built-in styles
- **classic:** one column, sans-serif 10.5pt, CAPS headings with a line, dates at the end of the job line.
- **modern:** like classic with navy (#1F4E79) bold headings and the portfolio link on its own line.
- **compact:** 9.75pt, bold headings, skills as one list; fits more on a page.

## From facts to a style (setup, "make it look like this")
Start from classic, then set each field from `inspect_resume.py` facts:
- `columns`: `column_hint.columns`. If 2, `sidebar_side` = `column_hint.side_of_narrow` (default left);
  put in the sidebar the sections whose headings sit on the narrow side of `split_x` (from their
  resume's text order: sidebar sections usually come first or last). Width 0.30 unless obviously wider.
- `font`: the top font's `family` (serif → liberation-serif, sans → liberation-sans).
- `size_body`: `body_size`, clamped to 9.0–12.0.
- `heading_style` and `accent_color`: from `heading_lines`. A non-black colour on headings → `colored`
  with that colour. All caps with no colour → caps-rule (or small-caps if smaller than body text).
  Bold and not caps → bold.
- `date_position`: `date_hint` (unknown → inline-right, and say so in the summary).
- `section_order` and titles: the order of their headings.
- `page_size`: `page_size` (other → from their country). `max_pages`: their page count, at most 2.
- `contact_layout`: two-line if their contact block is two lines or has a portfolio line.
Anything you set without a fact behind it, say in the summary ("I couldn't tell where your dates sit,
so I put them at the end of each job line").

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
