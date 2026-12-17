# Writing to their notes

Edit notes in place: change only the part you need. Never rewrite a whole note to change one line,
never delete or rename a note, and never touch text they wrote by hand except where a rule says so.
They edit these notes too.

## Posting note: `Job Postings/<Employer> - <Role>.md`
- **Name:** take `<Employer>` and `<Role>` from the posting, remove `/ \ : * ? " < > |`, line breaks
  and any leading dots, and keep each under 60 characters. The note always goes
  directly in `Job Postings/`, never in a folder the name suggests. Use the same name in the
  tracker's Posting link.
- New: the link on the first line if there is one, then the posting's text in a fenced block (open
  and close it with one more backtick than the longest run of backticks in the posting, at least
  three), no added headings. Obsidian then shows it as plain text: no images, HTML or embeds from
  the posting load when they open the note.
- Exists with different text: append `---`, `Re-fetched <YYYY-MM-DD>`, then the new text in a fenced
  block the same way. Never overwrite.

## Tracker: `Applications Tracker.md`
Columns: `Employer | Role | Date Applied | Status | Posting | Next Action | Follow-up Date`.
Find rows by searching for the employer. Match on **Employer + Role**: one employer can have several rows.
- **New row** (written at F0): insert it directly above the blank padding row (`|   |   |…`) that ends
  the table. Employer, Role, Date Applied empty, Status `Prep in progress`, Posting
  `[[Job Search/Job Postings/<Employer> - <Role>]]`, Next Action `Prep started <YYYY-MM-DD>`.
- **At F2:** Next Action becomes `Score ~<n>/100 before rewrite. Gaps: <short list>.`
- **At F7:** Next Action becomes `Score ~<n>/100 after rewrite (<what got confirmed>). Gaps: <structural>.
  Send resume[ and cover letter].`, and Status becomes `Not applied` (or `Not applicable` if they
  chose to skip).
- **Existing row:** update Role, Posting and Next Action only. **Never touch Date Applied or
  Follow-up Date**, and never change Status once it is `Applied` or later; those are theirs.
- Leave `## Status legend` alone.

## Confirmed facts (written right after the F3 answers)
For each fact they confirmed with real detail:
1. Append to `Fact Bank.md` under `## Confirmed`:
   `- <YYYY-MM-DD> · <Role> · <sentence ready for a resume> (asked for <Employer>)`.
2. If it's a story (a decision, a problem solved, a conflict), add a starter to `Stories.md`: a
   `## <title>` with Situation / What I did / Result, filled with what they said and blanks for the rest.
Facts they declined or were unsure about are not written anywhere.

## Master resume: `Master Resume.md`
Append one line under `## Tailored versions`:
`- <Employer> (<Role>) version: emphasized <X, Y>; <which roles carry it>. Open gap: <…>.`
Don't edit their role bullets unless they ask. New material goes to the Fact Bank.

## Missing notes or sections (every run)
The skill expects `template_version: 1` in `Profile.md`. If a note from
`assets/vault-template/Job Search/` is missing, copy it in. If a note is missing a `##` section the
template has, add the empty section at the end. Tell them in one line what you added. Never delete,
rename or reorder anything. If `template_version` is higher than this skill knows, say their notes
were made by a newer version and suggest updating the skill.

## Files
Resume and letter PDFs are offered as downloads in the chat. Nothing else gets written: no analysis
notes, no logs. The tracker row and the posting note are the record.
