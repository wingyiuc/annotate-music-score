# Score → part

The conductor has marked a full score (usually in red). Copy every mark that applies to this
player onto their part.

## 1. Map the score's bars too

```bash
$PY $SK/normalize.py "score.pdf" $W/score.pdf
$PY $SK/detect_bars.py $W/score.pdf $W/score_bars.json --score     # systems + system barlines
$PY $SK/overlay.py $W/score.pdf $W/score_bars.json $W/score_overlay
```
Map with the same fan-out and [agent-barmap.md](agent-barmap.md), with one difference: write **one
entry per system** (on its first staff, `S0` of the system) instead of one per staff. Then run
`build_barmap.py … $W/score_barmap.json`. Check that every movement has the same bar count in the
score map and the part map. If they differ, one of the maps is wrong; fix it before going on.

## 2. Find the marks

```bash
$PY $SK/red_ink.py $W/score.pdf $W/score_bars.json $W/red.json --barmap $W/score_barmap.json
```
Each coloured stroke group gets a page, a box, its nearest staff, above/on/below, the movement and
bar, and `spans_staves` (marks through several staves are usually meant for everyone). Pencil
(grey) marks can't be separated from print by colour, so for a pencil-marked score the agents
read the crops instead.

Have an agent name the instrument staves of each system in `W/score_staves.json`, and mark the
player's own staff with `"player": true`:
```json
[{"page": 4, "system": 0, "staff": 2, "name": "Clarinet", "player": true}]
```
`staff` is the S number on the score overlay. **Every system of every page needs its player entry**:
the review app's pointer boxes that staff, and `app_bars.py` prints a `CHECK` line (and `/health`
fails) for pages without one. Don't assume the same position throughout: scores drop resting
instruments, and the detector sometimes merges or misses a staff. Check the clef, key signature and
label of each system by eye. Where the player's staff has no S box of its own, add `"top"`: the y of
its top line, in points, in the frame of `score_bars.json`. The staves around it matter for the
vertical lens.

## 3. Turn marks into marks.json — fan out by movement

Each agent gets one movement and these:
- the score crops (whole systems): `crop_bars.py $W/score.pdf $W/score_bars.json $W/score_barmap.json …`;
- the part crops with numbered note heads;
- `red.json` for its bars;
- `score_staves.json`;
- [music-basics.md](music-basics.md), [marks.md](marks.md), [conventions.md](conventions.md) and `rules.md`.

For each red mark on or next to the player's staff, write the mark on the same note of the part,
with `why` = exactly what was drawn and where: `score p.44 bar 18, Clarinet staff: red accent ×3`.
Copy the conductor's choice faithfully: the side they put a mark on (they read stems as musicians
do), a shortened note drawn as flag + rest (`shorten`), written words verbatim. Only the spacing is
standardised ([marking-patterns.md](marking-patterns.md)). For marks through the whole system, or on
the top staff for everyone (tempo, "in 2", caesura, a fermata line), add them as global marks at
the movement heading or the bar. Then look at the instruments around this one: a mark that the
conductor put on every other staff of the section is meant for this one too. Write that as a
proposal in `W/unsure.json`, not a mark; the vertical lens and the judge decide.

Score transposition doesn't matter: marks follow bars and note order, not pitch. Count notes the
same way on both sides: the score shows the player's line, sometimes combined with another player's
(`a2`, chords). Pick the notes of this player's line (Clarinet **II** is usually the lower one).

## 4. Review

As in [review.md](review.md). In score mode the vertical lens is the most valuable one: a
conductor marks quickly, and players' parts end up missing what their neighbours got.
