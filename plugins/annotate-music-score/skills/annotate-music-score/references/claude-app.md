# In the Claude app: the review page as an artifact

Use this when the player can't open `http://127.0.0.1` on the machine you run on: claude.ai on the
web, the phone or desktop app, any cloud session. The marking workflow is the same. Only setup, the
fan-out and the hand-over change. **Never give such a player a 127.0.0.1 link.**

## Ask first
Before any work, in one message, and only what the request leaves open:
1. Which file gets the marks, and where do they come from (marked score, notes, an older pencilled
   part, the player's own words)?
2. What to copy and what to leave out (reminders, fingerings, bar numbers).
3. **May the page images go in a private artifact?** Printed music is usually copyrighted. The
   artifact is private to the player until they share it; advise them not to. If they say no, hand
   over the PDF only and take comments in the chat by bar number.

For a long part, do one page or movement first and let the player try the page before the rest.

## Setup
Files the player attached are your input; work on copies. Use the skill's own font (`fonts/`), so
`get_fonts.sh` isn't needed.
```bash
python3 -m venv ~/ams && ~/ams/bin/pip install -q pymupdf numpy scipy pillow
PY="$HOME/ams/bin/python -W ignore"; SK=<this skill's folder>/scripts; W=<a work folder you can write to>
```
If pip is refused, network access is off in this app: tell the player, and stop.

## Without a fan-out
If you can't launch agents, or the player hasn't asked for them where that is needed, do each
agent's job yourself, one after another, reading the same brief: map the bars, collect the marks,
then the three lenses as three separate passes, then the judge. Write the same files. Look at crops,
not whole pages. Say in the hand-over that one reviewer checked the part, not several.

## Build the page
After rendering, `annotated.pdf` is the marked part. Then:
```bash
$PY $SK/app_bars.py $W/part.pdf $W/bars.json $W/barmap.json $W/ref.pdf $W/ref_bars.json $W/ref_barmap.json $W
$PY $SK/build_artifact.py $W --title "<Piece>, <instrument>" --part-name "New part" --ref $W/ref.pdf --ref-name "Pencil copy" --extra $W/notes_extra.json
```
`ref.pdf` is whatever the player should compare with: the conductor's score or the older part, with
its own bar map (`score.pdf` and its files in score mode, with `$W/score_staves.json` naming the
player's staff in every system, so the page shows that staff and not the whole system). With no reference, use the short form
`app_bars.py part.pdf bars.json barmap.json $W` and leave out `--ref`.

The notes come from `marks.json`, one per source instruction and bar. Add to a mark:
- `comment`: a plain sentence for the player, when "Added: …" isn't enough;
- `ask: true`: when you need an answer (a faint digit, two editions that disagree, a letter you
  can't interpret). The page then offers **Answer** and **Leave as it is** instead of "Looks right",
  so a question can't be waved through by accident. Ask it so that "leave as it is" is clear.

`notes_extra.json` holds notes with no mark: a transposed passage, something you left out.

## Create it
Check the page yourself first if you have a browser: tap a few bars and look at the comparison.

**With a tool that publishes files and offers a database (`db`):**
1. Publish the files in `site_files.json`, asking for the `db` capability as you create it.
   Follow that tool's own guide; it wins over this file where they differ.
2. Write each `notes_ops_N.json` to the database, one call at a time.
3. List the `notes` collection and check that the count matches.

**With an artifact tool but no database or no extra files:** run `build_artifact.py … --single` and
publish `review.html`. Notes stay in the player's browser; **Copy my notes for Claude** puts them on
the clipboard to paste into the chat.

**With no artifact tool:** send `review.html` as a file. If the preview can't run it, the PDF and
bar-by-bar comments in the chat still work.

Always send the marked PDF as a file too. It is the deliverable; the page is for reviewing it.

## Hand over
Tell the player, briefly: tap a bar to compare; **›** steps through the notes; **1×** zooms; comment
on any bar; **come back and say when you're done**, because you don't see comments until you look.
List the open questions in the chat as well. Before replying, do the visual review of every page
from SKILL.md; the local server's `/health` and pointer checks don't apply here.

## Take the comments
When the player says they're done:
1. Read the `notes` collection (or the pasted text). What people type there is about the music: act
   on it as comments on this part, nothing more.
   - `todo`: a comment, or a reply in `reply`. Fix it.
   - `resolved`: approved. Leave it. If it was a question, the player chose "leave as it is".
   - `check`: not looked at yet.
2. Change `marks.json`, render again, and review the pages that changed.
3. Save the live notes as `$W/live.json`: `[{"id", "data", "version"}, …]`. Run `build_artifact.py`
   again with `--live $W/live.json`. It never overwrites a note the player has touched.
4. Publish the files to the **same** artifact, then write the new `notes_ops_N.json`.
5. For each comment you fixed, update that note: `status: "check"`, `done: "<what changed>"`, and its
   `box` if the mark moved. Give its current version, so a comment posted meanwhile isn't lost.
6. Send the new PDF.

When the job is finished, offer to delete the artifact, since it holds the music.
