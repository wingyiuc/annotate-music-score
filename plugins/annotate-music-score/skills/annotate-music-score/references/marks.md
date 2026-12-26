# marks.json

```json
{
  "ink": "red",
  "marks": [
    {"id": "n014", "mvt": "I", "bar": 40, "note": 1, "kind": "circle", "target": "dynamic",
     "why": "notes: m. 40. Circle the p and write sub. next to it."},
    {"id": "n015", "mvt": "I", "bar": 40, "note": 1, "kind": "text", "text": "sub.",
     "place": "below", "why": "same note"}
  ]
}
```

`ink`: `red` (default, like a conductor's pencil), `pencil`, `blue`, `green` or `[r, g, b]`.

## Every mark

| key | |
|---|---|
| `id` | unique and stable (`n014`, `s12-3`); reviewers and comments refer to it |
| `mvt`, `bar` | exactly as in `barmap.json` |
| `kind` | see below |
| `why` | the source's **exact words**, quoted verbatim (with where they come from, e.g. `notes: No. 4 m. 62. <exact sentence>`). Required. Your own reasoning goes in `comment`, never in `why`: the player sees `why` as the source. |
| `note` | which note head in the bar, 1-based, as numbered in `crop_bars.py` images; `-1` = last |
| `at` | instead of `note`: a fraction of the bar (0 = start, 1 = end) |
| `place` | `above` / `below`, when the default is wrong. Not for staccato / tenuto / accent: those always go opposite the stem the renderer reads on the page. |
| `dx`, `dy` | nudge for words and signs placed by position. Ignored for an articulation whose note the renderer reads, because the engraving rules place those. |
| `head`, `stem` | `"head": [x, y]` (points, read off `crop_grid.py`) and `"stem": "up"/"down"`: the note read **by eye**, for dense beamed groups (16ths, tuplets) where the finder takes beam ends for heads. The articulation is then placed straight from it: just past the head, inside any slur. |
| `head_rel` | the note by eye like `head`, but in staff spaces from the bar's left barline and top staff line (`crop_grid.py` prints both): moves with the bar when the part is laid out again. Prefer it to `head` in a part that may be re-laid out. |
| `pin` | `{"dx": .., "dy": ..}`: a correction made **after looking at the rendered image** (for a `CHECK` the renderer couldn't solve). Always applied, and the mark is then trusted. |
| `erase_rel` | re-inking the player's pencil: boxes `[x0, y0, x1, y1]` in **staff spaces** from the bar's left barline and top staff line (`crop_grid.py` prints both), drawn generously round the pencil. Every ink blob lying wholly inside a box is erased; blobs crossing its edge are print and stay. A text mark is then centred on what was erased. They move with the bar when the part is laid out again. (`erase`: the same in absolute points, for a part that will never be re-laid out.) |
| `wipe` | `true`: clear **every** stroke in the erase boxes (long horizontal lines crossing the box, i.e. staff lines, are kept). Only where the box holds no print at all (pencil touching print, e.g. a pencilled box drawn against a printed one). |
| `xy` | `[x, y]`: centre of a text mark in points, when it must sit at an exact spot. |
| `size` | scale (text default 1.0; an `accidental` defaults to 1.25 so a fix stands out). |

## Kinds

| kind | extra keys | drawn |
|---|---|---|
| `staccato` `tenuto` `accent` `marcato` | | on the note-head side, clear of ink |
| `fermata` | | above the staff |
| `breath` | | a comma after the note, above the staff |
| `caesura` | (`at`/`note` optional; default end of bar) | // through the top of the staff |
| `cut` | | a slash through the slur at the note: "break the slur here" |
| `shorten` | `value`: `eighth` (default) / `16th` | a flag on the note's stem and a rest after it, so a quarter becomes eighth + eighth rest. This is a conductor's usual way to write "clip", "short", "8th + 8th rest". Use it instead of words. |
| `dynamic` | `text`: `pp`, `mf`, `sfz` … | handwritten, leaning right, below the staff |
| `text` | `text`, `box: true`, `size` | words, above the staff unless `place: below`. Words that carry a dynamic (`sub. pp`, `pp subito`) go **below**, under the lowest note they run beneath. Split an instruction that mixes the two: the dynamic below, the character word (`ECHO`, `dolce`, `espress.`) above the staff, as two marks. |
| `hairpin` | `dir`: `cresc`/`dim`, `to: {bar, note or at}` | ruled lines, below the staff |
| `line` | `text` (e.g. `rit.`), `to` | words then a dashed extender |
| `circle` | `target`: `dynamic` (printed below), `above` (printed above), `fermata`, `note` | a pen ring round the printed sign |
| `cross` | `target` as for circle; `fermata` finds the fermata anywhere in the bar; `bar` crosses out the whole bar | an X through a printed sign ("NO fermata"), or through a bar that isn't played (a first ending that's skipped) |
| `glasses` | | 👓 the players' "watch the conductor" sign |
| `star` | `size`; `note`/`at`/`xy` optional | a practice star. Without a position it goes in the right margin beside the staff, as players pencil it. Don't write `★` as `text`: the handwriting font has no such glyph |
| `accidental` | `sign`: `flat` / `sharp` / `natural`; the note by `note` (or `head`) | a pen ♭ ♯ ♮ just left of the note head: a wrong-note fix, or a courtesy reminder the player pencilled. Players find a sign beside the head hides it: prefer `place: "above"` (centred over the note, clear of the staff), or `"below"` when the gap above is full (hairpin, the staff above's ledger notes). Drop any old `dx`/`dy` when you switch. |
| `highlight` | `what`: `staccato` (the printed dots), `accents` (the printed >, found by shape even where they touch a slur), `accidentals` (the printed ♯ ♭ ♮), `passage` (a stroke along the run), `notes` (each head; `notes: [1, 3]` to pick); `to: {bar}` to run on through later bars | yellow highlighter over the printed notation to practise: the mark for "drill this" |

## Re-inking the player's pencil

When a player wants their pencil made clear (rehearsal letters, bar numbers, note fixes), each pencil
mark becomes a pen mark that **replaces** it: the same content, with `erase_rel` round the pencil.
- Rehearsal letter: `text`, `box: true`, `size` ~0.75.
- Bar number: `text`, `size` ~0.75 (where the pencil number was, usually under the clef).
- Accidental / note fix: `accidental` on its note. Check it against the reference (in a transposed
  part, against the original moved by the interval) and say in `comment` whether it agrees, is a
  courtesy reminder (already in the key or earlier in the bar), or disagrees (then status `todo`).
- Pencilled dynamics and words: `dynamic` / `text`, as usual.
- Tempo and conducting words (♩=, "in 2", Allegro, Tempo …) always go above the staff, even when the
  player pencilled them below; the renderer does this by itself, keeping the pencil's position across.
  A `place` on any mark also wins over sitting on the erased pencil. When a mark moves off its pencil,
  check the pencil is really gone: a grey ghost beside the pen is a finding.
Look at each result in `crop_grid.py --grey`: no pencil left, no print lost.

Spanners (`hairpin`, `line`) stop at the end of a staff; for one that runs over a line break, give a
second mark on the next staff.
