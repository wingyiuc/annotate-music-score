# Review: three lenses and a judge

Run after the first render, before the player sees anything. Every reviewer (and the judge) reads [music-basics.md](music-basics.md) and
[marking-patterns.md](marking-patterns.md) first, and gets:
`marks.json`, `placed.json`, `rules.md`, [conventions.md](conventions.md), and the source material
(the notes / `items.json` and `dropped.json`, or the score crops). Reviewers **don't edit** anything;
they write findings.

Make crops of the rendered part with the marks boxed and labelled:
```bash
$PY $SK/crop_bars.py $W/annotated.pdf $W/bars.json $W/barmap.json $W/review_crops "II:1-40" --placed $W/placed.json
```

## Finding format (all lenses)

```json
{"lens": "bar", "id": "n014b", "mvt": "I", "bar": 40,
 "problem": "SUB. sits on top of the printed pp", "evidence": "crop I_31-80.png",
 "proposal": {"op": "edit", "id": "n014b", "set": {"place": "below", "dx": 6}}}
```
`proposal.op`: `edit` (change keys of a mark), `add` (a whole new mark), `remove` (an id), or
`none` (just flagging).

## Lens 1 — bar by bar
One agent per ~40 bars or per movement. For every mark in its range:
- Is it in the bar and on the note the source names? Count notes in the crop (cue notes, grace
  notes and tuplet numbers are not this player's notes).
- **Is every staccato / tenuto / accent on the note-head side, opposite the stem?** Look at the
  stem in the crop: stem down means the mark is above, and stem up means it is below. Any mark on
  the stem side is a finding. So is every "stem direction unclear" line the renderer printed:
  check those by eye.
- **Is it right at its note head?** An articulation below a dynamic or a hairpin, or more than a
  space from its head, is a finding.
- Is it readable? Does it touch notes, stems, beams or printed words? Is it the right size?
- Does it say what the source says, no more and no less?
- Is anything in the source for these bars **missing**?

## Lens 2 — vertical
- **Score mode**: one agent per movement compares, bar by bar, the red marks on *all* staves of the
  score with this part's marks. Flag a mark that is clearly meant for a whole section or the whole
  orchestra (same mark on the instruments around this one, or a mark through all staves) and is
  missing here. Also flag a mark copied from a neighbouring staff by mistake.
- **Notes mode**: one agent checks every item in `items.json` and `dropped.json`. Each item must
  be either dropped for a correct reason (not for this player) or represented in `marks.json`, or
  deliberately unmarked practice advice per `rules.md`. Re-read the group names carefully: "Brass
  (except trumpets)", "Winds", "Horn 3, Horn 4", named sentences inside other groups' notes.

## Lens 3 — global
One agent, whole piece. These are instructions written once for everyone:
- tempo words and metronome marks, "in 1/2/3/6";
- general pauses, caesuras through the whole score;
- repeats, endings, cuts ("no repeat this time"), Da Capo routes, movement order;
- "General." items.

Check that each is in the part, at the place it applies (usually the movement heading or the
repeat sign), exactly once, and that the route through repeats is unambiguous to a player reading
the part.

## The judge
A separate agent that was not a reviewer. It gets all findings plus everything above and decides
each one:
`{"finding": <index>, "decision": "fix" | "dismiss", "reason": "...", "change": <proposal, possibly corrected>}`.
- Check the claim against the crop and the source yourself; reviewers over-report.
- Prefer the player's stated rules over a reviewer's taste.
- Merge duplicates (two lenses often find the same thing).
- Never invent marks the source doesn't support.

Apply the `fix` changes to `marks.json`, re-render, and run lens 1 again on just the changed bars.
Keep `review_log.json` (findings + decisions) in `W` so the player can ask why something was or
wasn't marked.
