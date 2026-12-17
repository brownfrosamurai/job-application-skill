# Set up the Job Application Assistant (Mac, about 15 minutes)

You need: a Mac and the **Claude desktop app** (signed in). **Obsidian** (free) is recommended for reading your notes, but optional.

1. **Make a home for your notes.**
   - Recommended: **install Obsidian** from obsidian.md, open it and choose **Create new vault**.
     Name it anything (e.g. "Notes") and keep it in your **Documents** folder.
   - No Obsidian? Create a folder called `Job Search` in your **Documents** folder instead. You can
     open it in Obsidian later (**Open folder as vault**).
2. **Turn on code execution in Claude.** Claude desktop app → **Settings → Capabilities** → turn on
   **Code execution and file creation**.
3. **Add the skill.** Download [job-application-assistant.zip](https://github.com/brownfrosamurai/job-application-skill/releases/latest/download/job-application-assistant.zip)
   (don't unzip it). Claude → **Settings → Capabilities → Skills** → **Upload
   skill** → choose the zip. Make sure it's switched on.
4. **Let Claude see your notes.** Create a folder called `Job Search` inside your vault (or in
   Documents if you skipped Obsidian). Then Claude → **Settings → Extensions** → install the
   **Filesystem** extension → add only the `Job Search` folder as an allowed folder. Claude then sees
   your job notes and nothing else.
5. **Start.** In a new Claude chat, attach your current resume (Word or PDF) and type **set me up**.
   Claude creates your `Job Search` notes (in your vault if you use Obsidian), fills it in from your resume, asks a few
   questions and shows you how your resume will look.

Then: paste any job posting for a quick check, or say **apply** to get a tailored resume.

Menu names can change slightly between app versions; look for the closest match.
(Screenshots to be added after the first test run.)
