---
name: annotate-music-score
description: Put rehearsal markings onto a musician's part PDF in clean pen-style handwriting, copied from a conductor's marked-up score, a conductor's written notes (email, rehearsal list), an older pencilled part, or the player's own requests; reset passages for another instrument key (a part "in A" for a B-flat clarinet); check the result bar by bar and hand back a playable PDF plus a review page for comments, as a private artifact in the Claude app (phone too) or a local app in Claude Code. Use when someone wants marks, bowings, dynamics, accents, breaths, cuts, "circle the pp", tempo/conducting notes ("in 1") or conductor's comments added to a part, wants a marked score or old pencil markings transferred onto a part, or wants a part transposed for their instrument.
---

# Annotate a music part

The output is the player's **own part**, untouched, with markings added the way a careful player
would pencil them in: in the right bar, on the right note, clear of the printed ink, in a neat
handwriting style. Nothing is retyped or re-engraved, except a passage the player asks to have in
another instrument key ([references/transpose.md](references/transpose.md)).

## Where are you running?

| | Claude Code on the player's computer | the Claude app (web, phone, desktop), or any cloud session |
|---|---|---|
| can the player open `127.0.0.1` here? | yes | **no** |
| review page | `app/server.py` | a private artifact, made with `build_artifact.py` |
| agents | fan out as described | only if you can launch them; otherwise do the passes yourself, in turn |
| read | this file | this file, with **[references/claude-app.md](references/claude-app.md)** for setup, hand-over and comments |

If you aren't sure, treat it as the Claude app. Where this file says "agent", "server" or "review
app", claude-app.md says what to do there instead.

Four ways in. They can be combined: a conductor often marks the score *and* sends notes. Then
run both mode steps into the same `marks.json`, and let the vertical lens and the judge remove
duplicates.

| mode | input | reference |
|---|---|---|
| **score → part** | the conductor's marked full score (PDF) + the part | [references/mode-score.md](references/mode-score.md) |
| **notes → part** | the conductor's written notes (pasted text, email, PDF) + the part | [references/mode-notes.md](references/mode-notes.md) |
| **old part → part** | an older part with the player's pencil, often another edition + the clean part | [references/mode-pencil.md](references/mode-pencil.md) |
| **self** | the player says what they want marked | [references/mode-self.md](references/mode-self.md) |

### What differs between the ways in, and what is shared

| step | score → part | notes → part | self |
|---|---|---|---|
| map bars | the part **and** the score (`detect_bars --score`, one bar-map entry per system) | the part | the part |
| find instructions | `red_ink.py` lists every coloured mark with its staff and bar; agents read whole-system crops | agents split the notes into `items.json` (who it's for, which bars, exact words) | the player's words |
| `why` on each mark | what the conductor drew and where: `score p.44 bar 18, Clarinet staff: red accent ×3` | the conductor's exact sentence | the player's exact request |
| vertical lens | the same bar across every staff of the score | every note addressed to a group the player belongs to | only if the request mentions others |
| review app | part and score side by side, "Follow pointer" links bars (`app_bars.py`) | part only, each box quoting the note | part only |

**Old part → part** works like score → part, with the old part in the score's place: both are
mapped, `why` says where the pencil is, and the review page shows the two bar by bar.

Shared by all of them: `marks.json`, the renderer, notation rather than words, the highlighter for
drills, the three-lens review and the judge, and the two-level comment flow.

## Ground rules

- **Never publish, upload or commit the music or the notes.** Printed parts and scores are usually
  under copyright even when the composer isn't, and a conductor's markings and notes are their own
  work. Keep everything in a work folder. The one exception: in the Claude app, with the player's
  yes, the page images go into an artifact that is private to them. Never share it, and offer to
  delete it at the end.
- Never change the original PDF. Work on a normalised copy; every render starts from it.
- All marks live in one `marks.json` (spec: [references/marks.md](references/marks.md)). To change a
  mark, edit `marks.json` and re-render; never hand-edit the output PDF.
- Every mark carries `why`: the exact source words it came from, verbatim (the review boxes quote them
  to the player; the agent's reasoning goes in `comment`) (the note's words, or "score p12, red >
  over Cl. 2"). Reviewers and the player see it on hover.
- **Every agent that plans, places, reviews or judges marks reads
  [references/music-basics.md](references/music-basics.md) first.** It holds the notation rules the
  marks must follow (articulations opposite the stem, slur vs tie, cue notes, repeats, transposition …).
  Put it in every agent's brief, together with
  [references/marking-patterns.md](references/marking-patterns.md): how a conductor actually marks a
  part (which signs, their sizes and positions, measured on 1,356 real marks), and the corrections a
  player made. Use a sign, not words, wherever one exists (e.g. `shorten` for "clip it").
- Write marks the way players do: short (`SUB. pp`, `in 1`, `short!`), at the point where they
  act, and only what changes what they play or watch for. See
  [references/conventions.md](references/conventions.md).
- **Never guess at the source.** A digit you can't read, a letter you don't understand or two editions
  that disagree is a question for the player, not a decision.
- **Every update ends with a live preview link, with the bar pointer working.** (In the Claude app the
  link is the artifact.) This applies to
  any job on the player's music (marks, a draft, a reassembled or cleaned part), not only the
  marking workflow. A file path alone is not a hand-over: the player reviews and comments in the
  app. Follow **Hand over** below every time; it is not optional and has no shortcut.

## Hand over (after every update, every job)

Steps 1–3 and 5 apply everywhere. Steps 4, 6 and 7 are for the local app; in the Claude app follow
[references/claude-app.md](references/claude-app.md) instead.

1. **Bar map.** Every PDF shown in the app (the part and, if there is one, the score or reference)
   has a `barmap.json` made by the bar-mapping agents (Workflow step 2). For a part assembled from
   other PDFs, map the bars on the *sources* and carry them through the assembly, so a rebuild
   doesn't break them.
2. **Pages.** Render the current pages into `WORKDIR/part/` (and `score/`).
3. **Pointer.** Run `app_bars.py` *after* the pages, every time; a rebuild makes the old one stale.
4. **Server.** Start `app/server.py WORKDIR PORT` once and keep it running; it reloads itself.
   - The player may be commenting while you work. **Never write `annotations.json` directly while
     the server runs**: change comments with `scripts/ann_api.py` (one comment at a time, through the
     server's lock, like the browser), and pass `--port=PORT` to `review_boxes.py` so it does the
     same. A direct write can silently drop a comment the player just posted.
   - Never re-lay out pages while the player is reviewing unless they asked: their open boxes would
     no longer sit on the music. Mend locally instead (as with words cut at a page break).
   - It **refuses to start** without `app_bars.json` or with an empty one.
   - It shows a **red banner** to the player when the pointer is stale (page images newer than
     `app_bars.json`) or leaves part pages without bars.
5. **Visual review of every page (mandatory, before the player is asked to look again).** Visual
   reviewer agents look at *every page* of the marked PDF in zoomed strips (>=200 dpi), plus a
   before/after crop of every mark, and check: no mark covers or crowds a note, stem, beam, slur or
   other print (accidentals above their note, tempo/conducting words above the staff); erasing removed
   no printed ink (compare with the unmarked PDF: black ink that turned white is damage); no grey
   ghost of re-inked pencil next to its pen mark; no marks overlapping each other or cut off. Fix
   everything they find, rebuild, and re-review the changed pages until clean. Never hand over with
   an unreviewed page, even after a one-mark fix: a fix can damage its neighbours.
6. **Check.** `curl http://127.0.0.1:PORT/health` must return `"ok": true` with no warnings. Then
   look at one page of each kind with the paired boxes drawn, to see that the boxes sit on the
   right bars.
7. **Reply** with `http://127.0.0.1:PORT/?view=side-by-side` and the `/health` numbers (bars,
   paired). If the check failed, say so and fix it; never hand over a red banner.

## Setup (once per machine)

```bash
python3 -m venv ~/.annotate-music-score/venv
~/.annotate-music-score/venv/bin/pip install pymupdf numpy scipy pillow
# the handwriting font (Petaluma Script, SIL Open Font License) is in fonts/; scripts/get_fonts.sh fetches it if missing
```
`PY=~/.annotate-music-score/venv/bin/python`, `SK=<this skill's folder>/scripts`, and a work folder
`W`:

- **Working in a clone of this skill's repository** (the current folder has `input/` and `output/`): the
  player drops files in `input/` and collects results from `output/`. Read the part, score and notes from
  `input/` (list it if they don't name a file; ask if it isn't clear which is which), use
  `W=work/<piece>-<instrument>/`, and copy the finished PDF to `output/<piece>-<instrument>.pdf` after
  every render you hand over. Never change or delete anything in `input/`. All three folders are
  git-ignored: check with `git check-ignore <file>` before the first write, and never `git add -f` there.
- **Anywhere else:** a folder outside any git repository, e.g. `~/annotate/<piece>-<instrument>/`.

## Workflow

### 1. Prepare the part

```bash
$PY $SK/normalize.py "part.pdf" $W/part.pdf          # upright pages, no /Rotate
$PY $SK/detect_bars.py $W/part.pdf $W/bars.json      # staves + barlines (a proposal)
$PY $SK/overlay.py $W/part.pdf $W/bars.json $W/overlay
```

### 2. Map the bars — fan out

Split the pages into chunks of about 10 and give each chunk to its own agent with
[references/agent-barmap.md](references/agent-barmap.md). Each writes `notes_<chunk>.json`. Then:

```bash
$PY $SK/build_barmap.py --pdf $W/part.pdf $W/bars.json $W/notes_*.json $W/barmap.json
$PY $SK/overlay.py $W/part.pdf $W/bars.json $W/overlay $W/barmap.json   # now with bar numbers
```
Every "printed X, count says Y" line is a mistake somewhere before it: send that page back to its
agent with the message, rebuild, and repeat until the report is clean and each movement's last bar
matches the part. Don't place a single mark before the bar map is right.

### 3. Collect the marks — fan out

Follow the mode reference. In every mode the result is `marks.json`, made by agents (one per group
of movements, each writing `marks_<x>.json`) that look at bar crops with numbered note heads:

```bash
$PY $SK/crop_bars.py $W/part.pdf $W/bars.json $W/barmap.json $W/crops "II:12-13"
```

### 4. Render

```bash
$PY $SK/marks_tool.py merge $W/marks.json $W/marks_*.json
$PY $SK/marks_tool.py check $W/marks.json $W/barmap.json
```

```bash
$PY $SK/render_marks.py $W/part.pdf $W/bars.json $W/barmap.json $W/marks.json $W/annotated.pdf --placed $W/placed.json
```
The renderer finds free space for each mark and reports anything it couldn't place.

**Then the articulation check, every render, before any person sees the part.** `render_marks.py`
checks every dot, tenuto and accent the way a player would, and prints a `CHECK` line for each
failure:
- a mark on printed ink (on a note head, stem or beam);
- a dot touching a note;
- a mark more than about two spaces from its note head (more for accents outside the staff);
- a mark on the stem side.

It fixes what it can itself: it re-finds the head and keeps marks clear of slurs and dynamics.
Whatever is still flagged must be **looked at**. Crop the spot (`crop_bars.py`), view the image,
and correct the mark with a `pin` (`{"dx": .., "dy": ..}` in points, applied on top of the rules)
until the check line is gone. Don't hand over a part with `CHECK` lines; they are exactly the
mistakes a player finds on the first read.

**The check can't catch a wrong head.** It measures each mark against the head the finder found, so
when the finder takes beam ends for heads (dense 16ths, tuplets, figures in ledger lines) a mark can
pass every check and still sit on the wrong note. For every articulation in a beamed group of
sixteenths or a tuplet, look at the crop. If it is off, run `crop_grid.py` (a coordinate grid in
the renderer's frame), read each head and stem by eye, and give the mark `"head": [x, y]` and
`"stem"`:
```bash
$PY $SK/crop_grid.py $W/part.pdf $W/bars.json $W/barmap.json II 12 $W/grid.png
```

### 5. Review — the three lenses, then an independent judge

This is the step that makes the result trustworthy. Run it before the player ever sees the part.
Brief: [references/review.md](references/review.md).

1. **Bar by bar** (one agent per ~40 bars or per movement): every mark in its bar crop of the
   *rendered* part. Right bar, right note, legible, not touching printed ink, matches its `why`?
2. **Vertical / cross-part** (one agent per movement):
   - score mode: the same bar in every instrument of the score. A conductor often marks one staff
     and means a whole section ("all winds accent"), or marks the instruments above and below and
     forgets this one.
   - notes mode: every note addressed to a group this instrument belongs to (Woodwinds, Winds,
     Clarinets, "everyone" …) was considered, and notes for other instruments were not marked.
3. **Global / whole-score** (one agent): instructions written once for everyone. These include
   tempo words and metronome marks at the top of the system, "in 1" / "in 2", caesuras, repeats and
   cuts, Da Capo routes, movement order, and "General." notes. Are they in the part, at the right
   place, once?

Then **one independent judge agent**, which wasn't any of the reviewers, reads every finding,
checks it against the source and the crops, and decides `fix` / `dismiss`, giving a reason. It
learns the player's taste from any answers they have already given (see "learning from the
player"). Apply the fixes with `marks_tool.py apply $W/marks.json $W/decisions.json --log $W/review_log.json`,
re-render, and re-run lens 1 on the bars that changed.
Only judge decisions reach the player, never raw findings. **Don't hand the player a list of 100
findings.**

### 6. Hand over and take comments

This section is the local app. In the Claude app: [references/claude-app.md](references/claude-app.md).

```bash
$PY $SK/render_pages.py $W/annotated.pdf $W/part
echo '{"title": "<Piece> · <Instrument> annotations", "part": "<Instrument>"}' > $W/app.json
$PY $SK/app_bars.py $W/part.pdf $W/bars.json $W/barmap.json $W   # the bar pointer (every mode)
# score mode: the marked score beside the part, with bars linked. Needs $W/score_staves.json, which
# names the player's staff in every system (mode-score.md step 2)
$PY $SK/render_pages.py $W/score.pdf $W/score
$PY $SK/app_bars.py $W/part.pdf $W/bars.json $W/barmap.json $W/score.pdf $W/score_bars.json $W/score_barmap.json $W
```
**The bar pointer is essential; always set it up.** Wherever the mouse is, the app shows which
bar it is on: "<movement> · bar <n>" beside the pane's title, a box round the bar and a tab at the
page edge. Players and Claude both talk in bar numbers, so this is how a comment is placed and
checked. It comes from `app_bars.json`; without that file there is no pointer.

In score mode the app shows the conductor's score and the part **side by side, linked by a
pointer** (the **Follow pointer** button, on by default). `app_bars.json` pairs every part bar
with its score bar, matched by movement and number.
- Hover a bar in either pane: the other pane turns to that bar's page and boxes the same bar, with a
  red line at the same point in the bar. On the score the box sits on **the player's own staff**, never
  the whole system (the mouse may be anywhere in the system). Both panes
  show "<movement> · bar <n>".
- Click a comment box: the other pane points at the bar or bars it covers.
- Inside a multi-bar rest in the part, the pointer steps through its bars.
Check it once after setting up: hover a bar on each side. On the score, look at the box on every system
whose staff count is unusual: it must sit on the player's instrument.
```bash
$PY <skill>/app/server.py $W 18770        # http://127.0.0.1:18770/?view=side-by-side
```
Every comment box is at one of two levels, then archived:

| level | status | colour | meaning |
|---|---|---|---|
| 1 | `todo` | orange | **Finding, fix needed.** A comment from the player, or a finding from a reviewer. |
| 2 | `fixed` | green | **Fixed, review needed.** An agent made the change; no human has signed it off yet. |
| — | archived | grey (hidden unless **Show resolved & archived** is on) | The player clicked **✓ Resolved**. |

The player checks each level-2 box. If it's right, they click **✓ Resolved**: it's archived and the
app confirms it. If it's wrong, they type what's wrong and **Post**, or click **↺ Not fixed — send
back**: it goes back to level 1. An archived box can be reopened from the archive view.

**Checking many boxes fast.** Tell the player about these in every hand-over that has more than a
few level-2 boxes:
- Keys: **N**/**P** jump to the next/previous fixed box, turning the page to it; **R** resolves the
  open box and opens the next one; **Esc** closes it. While the cursor is in the comment field,
  letters type into it, so tell the player: **⌘↵** (Ctrl+Enter) posts the comment, **⌘⇧↵**
  (Ctrl+Shift+Enter) resolves and moves on, both from anywhere, and **Esc** leaves the field so the
  letter keys work again. Hovering any button shows its shortcut.
- **✓ Resolve fixed on this page** resolves every fixed box on the part page in view;
  **✓ Resolve all fixed** resolves every one. Both ask to confirm first, and both archive, so any
  box can still be reopened.

- **First hand-over**: every mark was made by one agent and checked by the reviewers and the judge,
  so each one is already level 2. Put a box round every mark group, carrying the source's own words,
  plus one for every instruction that was deliberately not marked, with the reason:
  ```bash
  $PY $SK/review_boxes.py $W --who "<conductor's name>" --items $W/items*.json --dropped $W/dropped_*.json
  ```
- Give the player the PDF path and the app link. They can also drag a box over anything and type
  a comment, which makes a new level-1 finding.
- When asked to "address the comments", read the `todo` boxes in `$W/annotations.json`, open each
  area with `crop_bars.py`, and change `marks.json` (`why` = the player's words). Re-render the PDF
  and the pages, then set each box's `status` to `fixed` with a one-line `note` saying what changed.
  The app polls and redraws.
- Commit nothing from `W` to a public place.

### Learning from the player

When the player answers a few findings ("yes, accents on all of these", "no, I don't need the
cue"), write the rule into `W/rules.md` in one line each. Pass `rules.md` to the judge and to every
later agent. It is what makes the next 100 decisions match the first five.

## Files

| file | made by | what |
|---|---|---|
| `part.pdf` | normalize.py | the clean part, upright |
| `bars.json` | detect_bars.py | staves and barlines as detected |
| `notes_*.json` | bar-map agents | corrections and printed numbers per staff |
| `barmap.json` | build_barmap.py | every bar's movement and number, corrected barlines |
| `score_staves.json` | you or an agent (score mode) | which staff of each score system is the player's |
| `marks.json` | mark agents (+ judge) | every mark, with its source |
| `annotated.pdf` | render_marks.py | the deliverable |
| `placed.json` | render_marks.py | where each mark went (review app, reviewers) |
| `annotations.json` | review app | the player's comments |
| `site/`, `notes_ops_*.json` | build_artifact.py | the artifact's files and notes (Claude app) |
| `rules.md` | you | the player's preferences, one per line |
