# Release checklist (run in the Claude desktop app before each release)

Use `scripts/release.sh --dry-run`, upload the zip on a **Free** account, and a fresh Obsidian vault in
`~/Documents` with the whole vault folder allowed in the Filesystem extension.

- [ ] 1. Setup with the creative-director Canva fixture → `Job Search/` created, style summary shown and confirmed, two columns.
- [ ] 2. Setup with the Word-template and Google Docs fixtures → sensible summaries.
- [ ] 3. Setup with an image-only PDF → presets offered, nothing chosen silently.
- [ ] 4. Quick check on `tests/personas/env-pm/posting-requires-registration.md` → score ≤ 60, P.Geo named as blocker, nothing written.
- [ ] 5. Full prep on a good-fit posting → PDF in their style, at most one suggestion per risk, one tracker row, Fact Bank entry, `Skill version` line.
- [ ] 6. Decline a suggestion, run another full prep → not repeated.
- [ ] 7. "Use the modern style"; "make it look like this" with a sample → summary, saved only on yes.
- [ ] 8. Stop a full prep after the gap questions; new chat "continue prep for <employer>" → no repeated questions.
- [ ] 9. Delete `Stories.md` → next run re-adds it and says so.
- [ ] 10. Repeat 5 on a Pro account.

Record results and anything that hit Free-plan limits in `docs/spikes/`.
