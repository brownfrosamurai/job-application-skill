# Scoring (score like a skeptical recruiter in their field)

| Component | Points | Full marks when |
|---|---|---|
| Required qualifications | 40 | every must-have has evidence |
| Experience level and scope | 20 | stated years and scope met |
| Industry / setting | 15 | same industry and same kind of work |
| Preferred qualifications | 10 | most preferred items evidenced |
| What they're really after | 15 | their record matches the 3 traits (below) |

**Their fixed facts come from `Profile.md`:** years of experience (as of `years_as_of`; add the time
since), field, licenses and certifications, location. Don't recompute them from the resume.

**Hard caps** (apply the lowest that fits):
- A **required license, certification or registration** they don't hold (e.g. RN, PMP when required,
  P.Eng, a driver's licence, a trade ticket) → max 60, and name it as a blocker. Usually it's a legal
  requirement, not a preference.
- A required core skill with zero evidence → max 65.
- A stated minimum 3 or more years above theirs → max 60.
- A required location, schedule or travel they can't meet → call it a "blocker", score anyway.

Always show the math on one line, e.g.
`Qualifications 30/40, Level 17/20, Setting 11/15, Preferred 6/10, Fit 10/15 = 74`.

## Scoring guide (same facts → same score)
**Step 0: fix the lists once.** At baseline, write the must-have list (at most 8 items, merging
near-duplicates) and the nice-to-have list straight from the posting's required and preferred
sections. Must-haves include anything the posting requires: skills, tools, licenses and
certifications, languages, physical requirements, shift or weekend availability, a driver's licence.
The rescore reuses these exact lists.

**What gets scored.** Quick check scores their record (`Master Resume.md` plus Fact Bank hits): the
best resume they could send today. Full-prep baseline scores the starting resume as written; the
rescore scores the new resume as written.

**Evidence levels** (each list item gets one):
- **Full (1):** a role or project bullet shows them doing it, or they confirmed it with detail in this
  chat. For "professional" or "paid" experience, only role bullets count.
- **Half (0.5):** only in the summary or skills, or only in a project/volunteer entry when the
  posting asks for professional experience.
- **None (0):** not there.

**Qualifications (40)** = round(40 × sum of must-have levels ÷ number of must-haves).
**Level (20):** start at 20 and subtract; floor 0.
- Posting minimum 1-2 years above theirs: −3
- Director/lead title or leading other leads, with no bullet behind it: −4
- Formal people management required ("manage a team of 8", "hire and develop staff") with none: −6
- Each other stated scope ask with no evidence (budget size, number of sites, client portfolio): −2,
  at most −4 total
**Setting (15):** pick one. 15 same industry and same work; 11 same industry or same work; 7 different
industry but the work transfers; 3 a specialized setting they've never worked in (when no cap applies).
**Preferred (10)** = round(10 × sum of levels ÷ number listed). None listed → 8.
**Fit (15):** write one sentence on who they're really trying to hire, name the 3 traits it implies
and keep them for the rescore. Each trait: 5 if a bullet shows it, 2 if only the summary or skills
support it, 0 if nothing does.

**Rounding:** whole numbers per component; add them; never adjust by feel. If the total looks wrong,
recheck one evidence level and say which changed.

## Reading what they're really after
- A theme repeated across duties, requirements and "about us" outweighs one bullet.
- Many named clients, teams or sites → a generalist who ramps fast; one focus → a specialist.
- Customer or outcome language → people who connect their work to results.
- Long hiring process, portfolio review or presentation round → judgment and communication count
  as much as skills.

## Gap tags (every gap and red flag gets exactly one)
- **Closeable:** probably true but not in their notes (used in passing, a number they didn't give,
  a duty they may have done). Check the Fact Bank first; ask only if it doesn't answer it.
- **Structural:** genuinely missing (a required license, years, a setting they've never worked in).
  Name it plainly; never ask about it.
- **Interview-only:** real but lives in conversation (a career change, a gap year, why they left).
  Point to `Stories.md` or say a story is missing.

## Iteration limits
Baseline → one rewrite → at most one more round, and only if a confirmed fact is still unused. The
score moves only when an evidence level or a trait moves. Rewording the same facts changes nothing.
